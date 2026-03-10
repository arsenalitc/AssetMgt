# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import date, datetime, timedelta


class AssetGatePass(models.Model):
    _name = 'asset.gate.pass'
    _description = 'Asset Gate Pass for External Repair'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'request_date desc, id desc'
    _rec_name = 'name'

    # Basic Info
    name = fields.Char(
        string='Gate Pass Number',
        readonly=True,
        copy=False,
        default=lambda self: _('New'),
        tracking=True
    )
    gate_pass_type = fields.Selection([
        ('returnable', 'Returnable'),
        ('non_returnable', 'Non-Returnable')
    ], string='Gate Pass Type', required=True, default='returnable', tracking=True)
    purpose = fields.Text(string='Purpose', required=True, tracking=True)

    # Equipment/Items
    equipment_id = fields.Many2one(
        'maintenance.equipment',
        string='Equipment',
        tracking=True,
        help='Main equipment being sent for repair'
    )
    item_ids = fields.One2many(
        'asset.gate.pass.item',
        'gate_pass_id',
        string='Items/Spares',
        help='Additional items, spares or parts included in the gate pass'
    )
    request_id = fields.Many2one(
        'maintenance.request',
        string='Related Work Order',
        tracking=True,
        help='Related maintenance work order if applicable'
    )

    # Vendor/Service Provider
    vendor_id = fields.Many2one(
        'res.partner',
        string='Service Provider',
        domain=[('supplier_rank', '>', 0)],
        tracking=True
    )
    vendor_address = fields.Text(string='Service Provider Address')
    vendor_contact = fields.Char(string='Contact Number')

    # Dates
    request_date = fields.Date(
        string='Request Date',
        default=fields.Date.context_today,
        required=True,
        tracking=True
    )
    expected_return_date = fields.Date(
        string='Expected Return Date',
        tracking=True,
        help='Expected return date for returnable items'
    )
    actual_return_date = fields.Date(
        string='Actual Return Date',
        readonly=True,
        tracking=True
    )
    overdue_days = fields.Integer(
        string='Overdue Days',
        compute='_compute_overdue_days',
        store=True,
        help='Number of days overdue for returnable items'
    )

    # BME Approval
    bme_requested_by = fields.Many2one(
        'res.users',
        string='BME Requested By',
        default=lambda self: self.env.user,
        tracking=True
    )
    bme_approval = fields.Boolean(
        string='BME Approved',
        default=False,
        tracking=True
    )
    bme_approver_id = fields.Many2one(
        'res.users',
        string='BME Approver',
        readonly=True,
        tracking=True
    )
    bme_approval_date = fields.Datetime(
        string='BME Approval Date',
        readonly=True,
        tracking=True
    )

    # HOD Approval
    hod_approval = fields.Boolean(
        string='HOD Approved',
        default=False,
        tracking=True
    )
    hod_approver_id = fields.Many2one(
        'res.users',
        string='HOD Approver',
        readonly=True,
        tracking=True
    )
    hod_approval_date = fields.Datetime(
        string='HOD Approval Date',
        readonly=True,
        tracking=True
    )

    # Admin Approval
    admin_approval = fields.Boolean(
        string='Admin Approved',
        default=False,
        tracking=True
    )
    admin_approver_id = fields.Many2one(
        'res.users',
        string='Admin Approver',
        readonly=True,
        tracking=True
    )
    admin_approval_date = fields.Datetime(
        string='Admin Approval Date',
        readonly=True,
        tracking=True
    )

    # Security Check-Out
    security_checkout_id = fields.Many2one(
        'res.users',
        string='Security Check-Out By',
        readonly=True,
        tracking=True
    )
    checkout_date = fields.Datetime(
        string='Check-Out Date',
        readonly=True,
        tracking=True
    )
    checkout_remarks = fields.Text(string='Check-Out Remarks')

    # Security Check-In
    security_checkin_id = fields.Many2one(
        'res.users',
        string='Security Check-In By',
        readonly=True,
        tracking=True
    )
    checkin_date = fields.Datetime(
        string='Check-In Date',
        readonly=True,
        tracking=True
    )
    checkin_remarks = fields.Text(string='Check-In Remarks')
    return_condition = fields.Selection([
        ('good', 'Good Condition'),
        ('damaged', 'Damaged'),
        ('partial', 'Partial Return')
    ], string='Return Condition', tracking=True)

    # State
    state = fields.Selection([
        ('draft', 'Draft'),
        ('pending_bme', 'Pending BME Approval'),
        ('pending_hod', 'Pending HOD Approval'),
        ('pending_admin', 'Pending Admin Approval'),
        ('approved', 'Approved'),
        ('checked_out', 'Checked Out'),
        ('checked_in', 'Checked In'),
        ('closed', 'Closed')
    ], string='Status', default='draft', required=True, tracking=True, copy=False)

    # Additional fields
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True
    )
    active = fields.Boolean(default=True)

    @api.model
    def create(self, vals):
        """Generate sequence number for gate pass"""
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('asset.gate.pass') or _('New')
        return super(AssetGatePass, self).create(vals)

    @api.depends('expected_return_date', 'actual_return_date', 'gate_pass_type', 'state')
    def _compute_overdue_days(self):
        """Compute overdue days for returnable gate passes"""
        today = date.today()
        for record in self:
            if record.gate_pass_type == 'returnable' and record.expected_return_date:
                if record.actual_return_date:
                    # Calculate overdue based on actual return date
                    delta = (record.actual_return_date - record.expected_return_date).days
                    record.overdue_days = delta if delta > 0 else 0
                elif record.state in ['checked_out', 'approved']:
                    # Calculate overdue based on current date if not yet returned
                    delta = (today - record.expected_return_date).days
                    record.overdue_days = delta if delta > 0 else 0
                else:
                    record.overdue_days = 0
            else:
                record.overdue_days = 0

    @api.onchange('vendor_id')
    def _onchange_vendor_id(self):
        """Auto-populate vendor address and contact"""
        if self.vendor_id:
            address_parts = []
            if self.vendor_id.street:
                address_parts.append(self.vendor_id.street)
            if self.vendor_id.street2:
                address_parts.append(self.vendor_id.street2)
            if self.vendor_id.city:
                address_parts.append(self.vendor_id.city)
            if self.vendor_id.state_id:
                address_parts.append(self.vendor_id.state_id.name)
            if self.vendor_id.zip:
                address_parts.append(self.vendor_id.zip)
            if self.vendor_id.country_id:
                address_parts.append(self.vendor_id.country_id.name)

            self.vendor_address = ', '.join(address_parts) if address_parts else ''
            self.vendor_contact = self.vendor_id.phone or self.vendor_id.mobile or ''

    @api.onchange('gate_pass_type')
    def _onchange_gate_pass_type(self):
        """Clear expected return date for non-returnable items"""
        if self.gate_pass_type == 'non_returnable':
            self.expected_return_date = False

    @api.constrains('expected_return_date', 'request_date')
    def _check_dates(self):
        """Validate expected return date is after request date"""
        for record in self:
            if record.expected_return_date and record.request_date:
                if record.expected_return_date < record.request_date:
                    raise ValidationError(_('Expected return date cannot be before request date.'))

    @api.constrains('gate_pass_type', 'expected_return_date')
    def _check_returnable_dates(self):
        """Validate expected return date is set for returnable gate passes"""
        for record in self:
            if record.gate_pass_type == 'returnable' and record.state not in ['draft'] and not record.expected_return_date:
                raise ValidationError(_('Expected return date is required for returnable gate passes.'))

    def action_submit(self):
        """Submit gate pass for BME approval"""
        for record in self:
            if record.state != 'draft':
                raise UserError(_('Only draft gate passes can be submitted.'))
            if not record.equipment_id and not record.item_ids:
                raise UserError(_('Please add at least one equipment or item to the gate pass.'))
            if not record.vendor_id:
                raise UserError(_('Please select a service provider.'))

            record.write({
                'state': 'pending_bme'
            })
            record.message_post(
                body=_('Gate Pass submitted for BME approval by %s.') % self.env.user.name,
                subject=_('Gate Pass Submitted')
            )
        return True

    def action_bme_approve(self):
        """BME approval action"""
        for record in self:
            if record.state != 'pending_bme':
                raise UserError(_('Gate pass must be in Pending BME Approval state.'))

            record.write({
                'bme_approval': True,
                'bme_approver_id': self.env.user.id,
                'bme_approval_date': fields.Datetime.now(),
                'state': 'pending_hod'
            })
            record.message_post(
                body=_('Gate Pass approved by BME: %s.') % self.env.user.name,
                subject=_('BME Approved')
            )
        return True

    def action_hod_approve(self):
        """HOD approval action"""
        for record in self:
            if record.state != 'pending_hod':
                raise UserError(_('Gate pass must be in Pending HOD Approval state.'))
            if not record.bme_approval:
                raise UserError(_('BME approval is required before HOD approval.'))

            record.write({
                'hod_approval': True,
                'hod_approver_id': self.env.user.id,
                'hod_approval_date': fields.Datetime.now(),
                'state': 'pending_admin'
            })
            record.message_post(
                body=_('Gate Pass approved by HOD: %s.') % self.env.user.name,
                subject=_('HOD Approved')
            )
        return True

    def action_admin_approve(self):
        """Admin approval action"""
        for record in self:
            if record.state != 'pending_admin':
                raise UserError(_('Gate pass must be in Pending Admin Approval state.'))
            if not record.hod_approval:
                raise UserError(_('HOD approval is required before Admin approval.'))

            record.write({
                'admin_approval': True,
                'admin_approver_id': self.env.user.id,
                'admin_approval_date': fields.Datetime.now(),
                'state': 'approved'
            })
            record.message_post(
                body=_('Gate Pass approved by Admin: %s.') % self.env.user.name,
                subject=_('Admin Approved')
            )
        return True

    def action_security_checkout(self):
        """Security check-out action"""
        for record in self:
            if record.state != 'approved':
                raise UserError(_('Gate pass must be approved before check-out.'))

            record.write({
                'security_checkout_id': self.env.user.id,
                'checkout_date': fields.Datetime.now(),
                'state': 'checked_out'
            })
            record.message_post(
                body=_('Items checked out by Security: %s.') % self.env.user.name,
                subject=_('Security Check-Out')
            )
        return True

    def action_security_checkin(self):
        """Security check-in action"""
        for record in self:
            if record.state != 'checked_out':
                raise UserError(_('Gate pass must be checked out before check-in.'))
            if record.gate_pass_type == 'non_returnable':
                raise UserError(_('Non-returnable items cannot be checked in.'))

            record.write({
                'security_checkin_id': self.env.user.id,
                'checkin_date': fields.Datetime.now(),
                'actual_return_date': fields.Date.context_today(self),
                'state': 'checked_in'
            })

            # Mark all items as returned
            for item in record.item_ids:
                item.write({
                    'returned': True,
                    'return_date': fields.Date.context_today(self)
                })

            record.message_post(
                body=_('Items checked in by Security: %s.') % self.env.user.name,
                subject=_('Security Check-In')
            )
        return True

    def action_close(self):
        """Close gate pass"""
        for record in self:
            if record.state not in ['checked_in', 'checked_out']:
                raise UserError(_('Only checked-in or checked-out gate passes can be closed.'))

            # For returnable items, check if checked in
            if record.gate_pass_type == 'returnable' and record.state != 'checked_in':
                raise UserError(_('Returnable items must be checked in before closing.'))

            record.write({
                'state': 'closed'
            })
            record.message_post(
                body=_('Gate Pass closed by %s.') % self.env.user.name,
                subject=_('Gate Pass Closed')
            )
        return True

    @api.model
    def _check_overdue(self):
        """Cron job to check and notify overdue returnable gate passes"""
        today = date.today()

        # Find overdue gate passes
        overdue_passes = self.search([
            ('gate_pass_type', '=', 'returnable'),
            ('state', '=', 'checked_out'),
            ('expected_return_date', '<', today),
            ('actual_return_date', '=', False)
        ])

        for gate_pass in overdue_passes:
            # Calculate overdue days
            overdue_days = (today - gate_pass.expected_return_date).days

            # Create activity for BME or assigned user
            activity_user = gate_pass.bme_requested_by or self.env.user

            # Check if activity already exists
            existing_activity = self.env['mail.activity'].search([
                ('res_id', '=', gate_pass.id),
                ('res_model_id', '=', self.env['ir.model']._get('asset.gate.pass').id),
                ('activity_type_id', '=', self.env.ref('mail.mail_activity_data_warning').id),
                ('user_id', '=', activity_user.id)
            ], limit=1)

            if not existing_activity:
                gate_pass.activity_schedule(
                    'mail.mail_activity_data_warning',
                    user_id=activity_user.id,
                    summary=_('Overdue Gate Pass'),
                    note=_('Gate Pass %s is overdue by %d days. Expected return date was %s.') % (
                        gate_pass.name,
                        overdue_days,
                        gate_pass.expected_return_date.strftime('%Y-%m-%d')
                    )
                )

            # Post message
            gate_pass.message_post(
                body=_('Gate Pass is overdue by %d days. Expected return: %s') % (
                    overdue_days,
                    gate_pass.expected_return_date.strftime('%Y-%m-%d')
                ),
                subject=_('Overdue Alert'),
                message_type='notification'
            )

        return True

    def action_reset_to_draft(self):
        """Reset gate pass to draft (for testing/correction)"""
        for record in self:
            if record.state in ['checked_out', 'checked_in', 'closed']:
                raise UserError(_('Cannot reset gate pass that has been checked out or closed.'))

            record.write({
                'state': 'draft',
                'bme_approval': False,
                'bme_approver_id': False,
                'bme_approval_date': False,
                'hod_approval': False,
                'hod_approver_id': False,
                'hod_approval_date': False,
                'admin_approval': False,
                'admin_approver_id': False,
                'admin_approval_date': False
            })
            record.message_post(
                body=_('Gate Pass reset to draft by %s.') % self.env.user.name,
                subject=_('Reset to Draft')
            )
        return True

    def unlink(self):
        """Prevent deletion of gate passes not in draft state"""
        for record in self:
            if record.state not in ['draft']:
                raise UserError(_('You cannot delete a gate pass that is not in draft state.'))
        return super(AssetGatePass, self).unlink()


class AssetGatePassItem(models.Model):
    _name = 'asset.gate.pass.item'
    _description = 'Asset Gate Pass Item/Spare'
    _order = 'id'

    name = fields.Char(
        string='Item Description',
        required=True,
        help='Description of the item, spare or part'
    )
    quantity = fields.Integer(
        string='Quantity',
        default=1,
        required=True
    )
    serial_no = fields.Char(
        string='Serial Number',
        help='Serial number or identification number of the item'
    )
    gate_pass_id = fields.Many2one(
        'asset.gate.pass',
        string='Gate Pass',
        required=True,
        ondelete='cascade',
        index=True
    )
    returned = fields.Boolean(
        string='Returned',
        default=False,
        help='Indicates if the item has been returned'
    )
    return_date = fields.Date(
        string='Return Date',
        help='Date when the item was returned'
    )
    return_condition = fields.Text(
        string='Return Condition',
        help='Condition of the item upon return'
    )

    # Related fields for convenience
    gate_pass_type = fields.Selection(
        related='gate_pass_id.gate_pass_type',
        string='Gate Pass Type',
        store=True,
        readonly=True
    )
    gate_pass_state = fields.Selection(
        related='gate_pass_id.state',
        string='Gate Pass Status',
        store=True,
        readonly=True
    )

    @api.constrains('quantity')
    def _check_quantity(self):
        """Validate quantity is positive"""
        for record in self:
            if record.quantity <= 0:
                raise ValidationError(_('Quantity must be greater than zero.'))

    @api.onchange('returned', 'return_date')
    def _onchange_returned(self):
        """Auto-set return date when marked as returned"""
        if self.returned and not self.return_date:
            self.return_date = fields.Date.context_today(self)
        elif not self.returned:
            self.return_date = False
            self.return_condition = False
