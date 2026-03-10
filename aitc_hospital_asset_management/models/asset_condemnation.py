# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import datetime


class AssetCondemnation(models.Model):
    _name = 'asset.condemnation'
    _description = 'Asset Condemnation'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'condemnation_date desc, id desc'

    # Basic Info
    name = fields.Char(
        string='Condemnation Reference',
        required=True,
        readonly=True,
        default='New',
        copy=False,
        tracking=True
    )
    equipment_id = fields.Many2one(
        'maintenance.equipment',
        string='Equipment',
        required=True,
        tracking=True,
        states={'disposed': [('readonly', True)], 'rejected': [('readonly', True)]}
    )
    request_id = fields.Many2one(
        'maintenance.request',
        string='Related Work Order',
        tracking=True
    )
    condemnation_date = fields.Date(
        string='Condemnation Date',
        default=fields.Date.context_today,
        tracking=True
    )

    # Reason & Details
    reason = fields.Text(
        string='Reason for Condemnation',
        required=True,
        tracking=True
    )
    condition_report = fields.Text(
        string='Condition Report',
        tracking=True
    )
    repair_history = fields.Text(
        string='Repair History Summary',
        tracking=True
    )
    total_repair_cost = fields.Monetary(
        string='Total Repair Cost',
        compute='_compute_total_repair_cost',
        store=True,
        currency_field='currency_id'
    )

    # Financial
    book_value = fields.Monetary(
        string='Book Value',
        currency_field='currency_id',
        tracking=True
    )
    scrap_value = fields.Monetary(
        string='Estimated Scrap Value',
        currency_field='currency_id',
        tracking=True
    )
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id
    )
    depreciation_value = fields.Monetary(
        string='Depreciation Value',
        currency_field='currency_id',
        tracking=True
    )

    # BME Approval
    bme_approval = fields.Boolean(
        string='BME Approval',
        default=False,
        tracking=True
    )
    bme_approver_id = fields.Many2one(
        'res.users',
        string='BME Approver',
        tracking=True
    )
    bme_approval_date = fields.Datetime(
        string='BME Approval Date',
        tracking=True
    )
    bme_remarks = fields.Text(
        string='BME Remarks',
        tracking=True
    )

    # HOD Approval
    hod_approval = fields.Boolean(
        string='HOD Approval',
        default=False,
        tracking=True
    )
    hod_approver_id = fields.Many2one(
        'res.users',
        string='HOD Approver',
        tracking=True
    )
    hod_approval_date = fields.Datetime(
        string='HOD Approval Date',
        tracking=True
    )
    hod_remarks = fields.Text(
        string='HOD Remarks',
        tracking=True
    )

    # Admin Approval
    admin_approval = fields.Boolean(
        string='Admin Approval',
        default=False,
        tracking=True
    )
    admin_approver_id = fields.Many2one(
        'res.users',
        string='Admin Approver',
        tracking=True
    )
    admin_approval_date = fields.Datetime(
        string='Admin Approval Date',
        tracking=True
    )
    admin_remarks = fields.Text(
        string='Admin Remarks',
        tracking=True
    )

    # Management Approval
    management_approval = fields.Boolean(
        string='Management Approval',
        default=False,
        tracking=True
    )
    management_approver_id = fields.Many2one(
        'res.users',
        string='Management Approver',
        tracking=True
    )
    management_approval_date = fields.Datetime(
        string='Management Approval Date',
        tracking=True
    )
    management_remarks = fields.Text(
        string='Management Remarks',
        tracking=True
    )

    # Committee
    committee_member_ids = fields.Many2many(
        'res.users',
        'asset_condemnation_committee_rel',
        'condemnation_id',
        'user_id',
        string='Committee Members',
        tracking=True
    )
    committee_meeting_date = fields.Date(
        string='Committee Meeting Date',
        tracking=True
    )
    committee_decision = fields.Text(
        string='Committee Decision',
        tracking=True
    )

    # Disposal
    disposal_method = fields.Selection([
        ('auction', 'Auction'),
        ('scrap', 'Scrap'),
        ('donate', 'Donate'),
        ('trade_in', 'Trade In')
    ], string='Disposal Method', tracking=True)
    disposal_date = fields.Date(
        string='Disposal Date',
        tracking=True
    )
    disposal_value = fields.Monetary(
        string='Disposal Value',
        currency_field='currency_id',
        tracking=True
    )
    disposal_buyer = fields.Char(
        string='Disposal Buyer',
        tracking=True
    )
    disposal_remarks = fields.Text(
        string='Disposal Remarks',
        tracking=True
    )

    # State
    state = fields.Selection([
        ('draft', 'Draft'),
        ('pending_bme', 'Pending BME Approval'),
        ('pending_hod', 'Pending HOD Approval'),
        ('pending_admin', 'Pending Admin Approval'),
        ('pending_mgmt', 'Pending Management Approval'),
        ('approved', 'Approved'),
        ('disposed', 'Disposed'),
        ('rejected', 'Rejected')
    ], string='Status', default='draft', required=True, tracking=True)

    # Additional fields for better tracking
    user_id = fields.Many2one(
        'res.users',
        string='Requested By',
        default=lambda self: self.env.user,
        tracking=True
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company
    )

    @api.model
    def create(self, vals):
        """Override create to generate sequence number"""
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('asset.condemnation') or 'New'
        return super(AssetCondemnation, self).create(vals)

    @api.depends('equipment_id')
    def _compute_total_repair_cost(self):
        """Compute total repair cost from maintenance requests"""
        for record in self:
            if record.equipment_id:
                requests = self.env['maintenance.request'].search([
                    ('equipment_id', '=', record.equipment_id.id),
                    ('stage_id.done', '=', True)
                ])
                total_cost = sum(requests.mapped('cost'))
                record.total_repair_cost = total_cost
            else:
                record.total_repair_cost = 0.0

    def action_submit(self):
        """Submit condemnation request for BME approval"""
        for record in self:
            if record.state != 'draft':
                raise UserError(_('Only draft condemnation requests can be submitted.'))

            record.write({
                'state': 'pending_bme'
            })

            # Post message
            record.message_post(
                body=_('Condemnation request submitted for BME approval.'),
                subject=_('Condemnation Submitted')
            )

            # Create activity for BME approval
            self._create_approval_activity('pending_bme')

    def action_bme_approve(self):
        """BME approves the condemnation request"""
        for record in self:
            if record.state != 'pending_bme':
                raise UserError(_('Only condemnation requests pending BME approval can be approved.'))

            record.write({
                'bme_approval': True,
                'bme_approver_id': self.env.user.id,
                'bme_approval_date': fields.Datetime.now(),
                'state': 'pending_hod'
            })

            # Post message
            record.message_post(
                body=_('BME approved the condemnation request. Remarks: %s') % (record.bme_remarks or 'None'),
                subject=_('BME Approved')
            )

            # Mark activity as done and create next activity
            self._mark_activity_done()
            self._create_approval_activity('pending_hod')

    def action_bme_reject(self):
        """BME rejects the condemnation request"""
        for record in self:
            if record.state != 'pending_bme':
                raise UserError(_('Only condemnation requests pending BME approval can be rejected.'))

            record.write({
                'bme_approval': False,
                'bme_approver_id': self.env.user.id,
                'bme_approval_date': fields.Datetime.now(),
                'state': 'rejected'
            })

            # Post message
            record.message_post(
                body=_('BME rejected the condemnation request. Remarks: %s') % (record.bme_remarks or 'None'),
                subject=_('BME Rejected')
            )

            # Mark activity as done
            self._mark_activity_done()

    def action_hod_approve(self):
        """HOD approves the condemnation request"""
        for record in self:
            if record.state != 'pending_hod':
                raise UserError(_('Only condemnation requests pending HOD approval can be approved.'))

            record.write({
                'hod_approval': True,
                'hod_approver_id': self.env.user.id,
                'hod_approval_date': fields.Datetime.now(),
                'state': 'pending_admin'
            })

            # Post message
            record.message_post(
                body=_('HOD approved the condemnation request. Remarks: %s') % (record.hod_remarks or 'None'),
                subject=_('HOD Approved')
            )

            # Mark activity as done and create next activity
            self._mark_activity_done()
            self._create_approval_activity('pending_admin')

    def action_hod_reject(self):
        """HOD rejects the condemnation request"""
        for record in self:
            if record.state != 'pending_hod':
                raise UserError(_('Only condemnation requests pending HOD approval can be rejected.'))

            record.write({
                'hod_approval': False,
                'hod_approver_id': self.env.user.id,
                'hod_approval_date': fields.Datetime.now(),
                'state': 'rejected'
            })

            # Post message
            record.message_post(
                body=_('HOD rejected the condemnation request. Remarks: %s') % (record.hod_remarks or 'None'),
                subject=_('HOD Rejected')
            )

            # Mark activity as done
            self._mark_activity_done()

    def action_admin_approve(self):
        """Admin approves the condemnation request"""
        for record in self:
            if record.state != 'pending_admin':
                raise UserError(_('Only condemnation requests pending Admin approval can be approved.'))

            record.write({
                'admin_approval': True,
                'admin_approver_id': self.env.user.id,
                'admin_approval_date': fields.Datetime.now(),
                'state': 'pending_mgmt'
            })

            # Post message
            record.message_post(
                body=_('Admin approved the condemnation request. Remarks: %s') % (record.admin_remarks or 'None'),
                subject=_('Admin Approved')
            )

            # Mark activity as done and create next activity
            self._mark_activity_done()
            self._create_approval_activity('pending_mgmt')

    def action_admin_reject(self):
        """Admin rejects the condemnation request"""
        for record in self:
            if record.state != 'pending_admin':
                raise UserError(_('Only condemnation requests pending Admin approval can be rejected.'))

            record.write({
                'admin_approval': False,
                'admin_approver_id': self.env.user.id,
                'admin_approval_date': fields.Datetime.now(),
                'state': 'rejected'
            })

            # Post message
            record.message_post(
                body=_('Admin rejected the condemnation request. Remarks: %s') % (record.admin_remarks or 'None'),
                subject=_('Admin Rejected')
            )

            # Mark activity as done
            self._mark_activity_done()

    def action_mgmt_approve(self):
        """Management approves the condemnation request"""
        for record in self:
            if record.state != 'pending_mgmt':
                raise UserError(_('Only condemnation requests pending Management approval can be approved.'))

            record.write({
                'management_approval': True,
                'management_approver_id': self.env.user.id,
                'management_approval_date': fields.Datetime.now(),
                'state': 'approved'
            })

            # Update equipment status to condemned
            record._update_equipment_condemned()

            # Post message
            record.message_post(
                body=_('Management approved the condemnation request. Remarks: %s') % (record.management_remarks or 'None'),
                subject=_('Management Approved')
            )

            # Mark activity as done
            self._mark_activity_done()

    def action_mgmt_reject(self):
        """Management rejects the condemnation request"""
        for record in self:
            if record.state != 'pending_mgmt':
                raise UserError(_('Only condemnation requests pending Management approval can be rejected.'))

            record.write({
                'management_approval': False,
                'management_approver_id': self.env.user.id,
                'management_approval_date': fields.Datetime.now(),
                'state': 'rejected'
            })

            # Post message
            record.message_post(
                body=_('Management rejected the condemnation request. Remarks: %s') % (record.management_remarks or 'None'),
                subject=_('Management Rejected')
            )

            # Mark activity as done
            self._mark_activity_done()

    def action_dispose(self):
        """Mark the condemnation as disposed"""
        for record in self:
            if record.state != 'approved':
                raise UserError(_('Only approved condemnation requests can be disposed.'))

            if not record.disposal_method:
                raise UserError(_('Please specify the disposal method before disposing.'))

            record.write({
                'state': 'disposed',
                'disposal_date': fields.Date.context_today(self)
            })

            # Update equipment status
            if record.equipment_id:
                record.equipment_id.write({
                    'active': False
                })

            # Post message
            record.message_post(
                body=_('Asset disposed via %s. Disposal Value: %s') % (
                    dict(record._fields['disposal_method'].selection).get(record.disposal_method),
                    record.disposal_value
                ),
                subject=_('Asset Disposed')
            )

    def _update_equipment_condemned(self):
        """Mark equipment as condemned"""
        for record in self:
            if record.equipment_id:
                # Update equipment to condemned status
                # This assumes there's a field or state to mark equipment as condemned
                # Adjust based on your maintenance.equipment model customization
                record.equipment_id.message_post(
                    body=_('Equipment condemned via condemnation request %s') % record.name,
                    subject=_('Equipment Condemned')
                )

    def _create_approval_activity(self, state):
        """Create approval activity for next approver"""
        for record in self:
            activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)

            if state == 'pending_bme':
                summary = _('BME Approval Required for Condemnation')
                note = _('Please review and approve/reject the condemnation request for %s') % record.equipment_id.name
            elif state == 'pending_hod':
                summary = _('HOD Approval Required for Condemnation')
                note = _('Please review and approve/reject the condemnation request for %s') % record.equipment_id.name
            elif state == 'pending_admin':
                summary = _('Admin Approval Required for Condemnation')
                note = _('Please review and approve/reject the condemnation request for %s') % record.equipment_id.name
            elif state == 'pending_mgmt':
                summary = _('Management Approval Required for Condemnation')
                note = _('Please review and approve/reject the condemnation request for %s') % record.equipment_id.name
            else:
                return

            if activity_type:
                record.activity_schedule(
                    activity_type_id=activity_type.id,
                    summary=summary,
                    note=note,
                    user_id=self.env.user.id
                )

    def _mark_activity_done(self):
        """Mark current activity as done"""
        for record in self:
            activities = self.env['mail.activity'].search([
                ('res_id', '=', record.id),
                ('res_model', '=', 'asset.condemnation'),
                ('user_id', '=', self.env.user.id)
            ])
            if activities:
                activities.action_feedback(feedback='Processed')

    @api.constrains('disposal_value', 'scrap_value', 'book_value')
    def _check_financial_values(self):
        """Validate financial values"""
        for record in self:
            if record.disposal_value and record.disposal_value < 0:
                raise ValidationError(_('Disposal value cannot be negative.'))
            if record.scrap_value and record.scrap_value < 0:
                raise ValidationError(_('Scrap value cannot be negative.'))
            if record.book_value and record.book_value < 0:
                raise ValidationError(_('Book value cannot be negative.'))

    @api.constrains('condemnation_date', 'disposal_date')
    def _check_dates(self):
        """Validate dates"""
        for record in self:
            if record.disposal_date and record.condemnation_date:
                if record.disposal_date < record.condemnation_date:
                    raise ValidationError(_('Disposal date cannot be earlier than condemnation date.'))

    def unlink(self):
        """Prevent deletion of non-draft records"""
        for record in self:
            if record.state not in ['draft', 'rejected']:
                raise UserError(_('You cannot delete a condemnation request that is not in draft or rejected state.'))
        return super(AssetCondemnation, self).unlink()
