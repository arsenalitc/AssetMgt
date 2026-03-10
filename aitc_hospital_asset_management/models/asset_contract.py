# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta


class AssetContract(models.Model):
    _name = 'asset.contract'
    _description = 'Asset Contract Management'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'start_date desc, name'
    _rec_name = 'name'

    # ========================================
    # 1. BASIC INFO
    # ========================================
    name = fields.Char(
        string='Contract Reference',
        required=True,
        copy=False,
        readonly=True,
        default='New',
        tracking=True
    )
    contract_type = fields.Selection(
        selection=[
            ('warranty', 'Warranty'),
            ('amc', 'AMC (Annual Maintenance Contract)'),
            ('cmc', 'CMC (Comprehensive Maintenance Contract)'),
            ('rental', 'Rental')
        ],
        string='Contract Type',
        required=True,
        tracking=True
    )
    description = fields.Text(
        string='Description',
        tracking=True
    )

    # ========================================
    # 2. EQUIPMENT & VENDOR
    # ========================================
    equipment_ids = fields.Many2many(
        comodel_name='maintenance.equipment',
        relation='asset_contract_equipment_rel',
        column1='contract_id',
        column2='equipment_id',
        string='Equipment',
        tracking=True
    )
    equipment_count = fields.Integer(
        string='Equipment Count',
        compute='_compute_equipment_count',
        store=True
    )
    vendor_id = fields.Many2one(
        comodel_name='res.partner',
        string='Vendor',
        required=True,
        domain=[('is_company', '=', True)],
        tracking=True
    )
    vendor_contact = fields.Char(
        string='Vendor Contact Person',
        tracking=True
    )
    vendor_email = fields.Char(
        string='Vendor Email',
        tracking=True
    )
    vendor_phone = fields.Char(
        string='Vendor Phone',
        tracking=True
    )

    # ========================================
    # 3. CONTRACT PERIOD
    # ========================================
    start_date = fields.Date(
        string='Start Date',
        required=True,
        tracking=True
    )
    end_date = fields.Date(
        string='End Date',
        required=True,
        tracking=True
    )
    duration_months = fields.Integer(
        string='Duration (Months)',
        compute='_compute_duration_months',
        store=True
    )

    # ========================================
    # 4. FINANCIAL
    # ========================================
    contract_value = fields.Monetary(
        string='Contract Value',
        currency_field='currency_id',
        tracking=True
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
        required=True
    )
    payment_terms = fields.Selection(
        selection=[
            ('monthly', 'Monthly'),
            ('quarterly', 'Quarterly'),
            ('half_yearly', 'Half Yearly'),
            ('annually', 'Annually')
        ],
        string='Payment Terms',
        tracking=True
    )
    escalation_type = fields.Selection(
        selection=[
            ('none', 'No Escalation'),
            ('fixed', 'Fixed Amount'),
            ('percentage', 'Percentage')
        ],
        string='Escalation Type',
        default='none',
        tracking=True
    )
    escalation_value = fields.Float(
        string='Escalation Value',
        help='Fixed amount or percentage value for escalation',
        tracking=True
    )

    # ========================================
    # 5. RENEWAL & ALERTS
    # ========================================
    renewal_reminder_days = fields.Integer(
        string='Renewal Reminder (Days)',
        default=60,
        help='Number of days before expiry to send renewal reminder',
        tracking=True
    )
    is_expiring_soon = fields.Boolean(
        string='Expiring Soon',
        compute='_compute_expiry_details',
        store=True,
        help='True if contract is expiring within renewal reminder days'
    )
    days_to_expiry = fields.Integer(
        string='Days to Expiry',
        compute='_compute_expiry_details',
        store=True
    )

    # ========================================
    # 6. EXCLUSIONS & TERMS
    # ========================================
    exclusion_ids = fields.One2many(
        comodel_name='asset.contract.exclusion',
        inverse_name='contract_id',
        string='Exclusions',
        copy=True
    )
    terms_conditions = fields.Html(
        string='Terms & Conditions'
    )

    # ========================================
    # 7. STATE
    # ========================================
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('active', 'Active'),
            ('expired', 'Expired'),
            ('renewed', 'Renewed'),
            ('cancelled', 'Cancelled')
        ],
        string='Status',
        default='draft',
        required=True,
        tracking=True
    )

    # ========================================
    # 8. LINKED RECORDS
    # ========================================
    maintenance_request_ids = fields.One2many(
        comodel_name='maintenance.request',
        inverse_name='contract_id',
        string='Maintenance Requests',
        readonly=True
    )
    maintenance_request_count = fields.Integer(
        string='Maintenance Count',
        compute='_compute_maintenance_request_count'
    )
    bill_ids = fields.One2many(
        comodel_name='asset.contract.bill',
        inverse_name='contract_id',
        string='Bills',
        copy=False
    )
    bill_count = fields.Integer(
        string='Bill Count',
        compute='_compute_bill_count'
    )

    # ========================================
    # 9. ADDITIONAL FIELDS
    # ========================================
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True
    )
    active = fields.Boolean(
        default=True
    )
    renewal_contract_id = fields.Many2one(
        comodel_name='asset.contract',
        string='Renewed To',
        readonly=True,
        help='Contract created from renewal'
    )
    parent_contract_id = fields.Many2one(
        comodel_name='asset.contract',
        string='Parent Contract',
        readonly=True,
        help='Original contract if this is a renewal'
    )

    # ========================================
    # COMPUTE METHODS
    # ========================================
    @api.depends('equipment_ids')
    def _compute_equipment_count(self):
        for record in self:
            record.equipment_count = len(record.equipment_ids)

    @api.depends('start_date', 'end_date')
    def _compute_duration_months(self):
        for record in self:
            if record.start_date and record.end_date:
                delta = relativedelta(record.end_date, record.start_date)
                record.duration_months = delta.years * 12 + delta.months
            else:
                record.duration_months = 0

    @api.depends('end_date', 'renewal_reminder_days', 'state')
    def _compute_expiry_details(self):
        today = fields.Date.today()
        for record in self:
            if record.end_date and record.state == 'active':
                days_diff = (record.end_date - today).days
                record.days_to_expiry = days_diff
                record.is_expiring_soon = days_diff <= record.renewal_reminder_days and days_diff >= 0
            else:
                record.days_to_expiry = 0
                record.is_expiring_soon = False

    def _compute_maintenance_request_count(self):
        for record in self:
            record.maintenance_request_count = len(record.maintenance_request_ids)

    @api.depends('bill_ids')
    def _compute_bill_count(self):
        for record in self:
            record.bill_count = len(record.bill_ids)

    # ========================================
    # CONSTRAINTS
    # ========================================
    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for record in self:
            if record.start_date and record.end_date:
                if record.start_date > record.end_date:
                    raise ValidationError(_('End date must be after start date.'))

    @api.constrains('contract_value')
    def _check_contract_value(self):
        for record in self:
            if record.contract_value < 0:
                raise ValidationError(_('Contract value cannot be negative.'))

    @api.constrains('escalation_value', 'escalation_type')
    def _check_escalation_value(self):
        for record in self:
            if record.escalation_type == 'percentage' and record.escalation_value > 100:
                raise ValidationError(_('Escalation percentage cannot exceed 100%.'))
            if record.escalation_type != 'none' and record.escalation_value < 0:
                raise ValidationError(_('Escalation value cannot be negative.'))

    # ========================================
    # ONCHANGE METHODS
    # ========================================
    @api.onchange('vendor_id')
    def _onchange_vendor_id(self):
        if self.vendor_id:
            self.vendor_email = self.vendor_id.email
            self.vendor_phone = self.vendor_id.phone
            # Get primary contact if available
            contacts = self.vendor_id.child_ids.filtered(lambda c: c.type == 'contact')
            if contacts:
                self.vendor_contact = contacts[0].name

    @api.onchange('start_date', 'duration_months')
    def _onchange_start_date_duration(self):
        if self.start_date and self.duration_months:
            self.end_date = self.start_date + relativedelta(months=self.duration_months)

    # ========================================
    # CRUD METHODS
    # ========================================
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                contract_type = vals.get('contract_type', '')
                sequence_code = f'asset.contract.{contract_type}' if contract_type else 'asset.contract'
                vals['name'] = self.env['ir.sequence'].next_by_code(sequence_code) or 'New'
        return super().create(vals_list)

    def write(self, vals):
        # Check if state is changing to expired and update related equipment
        if vals.get('state') == 'expired':
            self._update_equipment_on_expiry()
        return super().write(vals)

    def unlink(self):
        if any(rec.state not in ['draft', 'cancelled'] for rec in self):
            raise UserError(_('You cannot delete a contract that is not in draft or cancelled state.'))
        return super().unlink()

    # ========================================
    # ACTION METHODS
    # ========================================
    def action_activate(self):
        """Activate the contract"""
        for record in self:
            if record.state != 'draft':
                raise UserError(_('Only draft contracts can be activated.'))

            # Check if dates are valid
            today = fields.Date.today()
            if record.start_date > today:
                raise UserError(_('Cannot activate contract with future start date. Please wait until %s.') % record.start_date)

            record.write({'state': 'active'})

            # Send notification
            record.message_post(
                body=_('Contract %s has been activated.') % record.name,
                subject=_('Contract Activated'),
                message_type='notification'
            )

            # Update equipment with contract information
            record._update_equipment_contract()

        return True

    def action_expire(self):
        """Mark contract as expired"""
        for record in self:
            if record.state != 'active':
                raise UserError(_('Only active contracts can be expired.'))

            record.write({'state': 'expired'})

            # Send notification
            record.message_post(
                body=_('Contract %s has been marked as expired.') % record.name,
                subject=_('Contract Expired'),
                message_type='notification'
            )

            # Update equipment
            record._update_equipment_on_expiry()

        return True

    def action_renew(self):
        """Create a renewal contract"""
        self.ensure_one()

        if self.state not in ['active', 'expired']:
            raise UserError(_('Only active or expired contracts can be renewed.'))

        if self.renewal_contract_id:
            raise UserError(_('This contract has already been renewed. Renewed contract: %s') % self.renewal_contract_id.name)

        # Calculate new dates
        new_start_date = self.end_date + timedelta(days=1)
        new_end_date = new_start_date + relativedelta(months=self.duration_months)

        # Calculate escalated value
        new_value = self.contract_value
        if self.escalation_type == 'fixed':
            new_value += self.escalation_value
        elif self.escalation_type == 'percentage':
            new_value += (new_value * self.escalation_value / 100)

        # Create renewal contract
        renewal_vals = {
            'contract_type': self.contract_type,
            'description': self.description,
            'equipment_ids': [(6, 0, self.equipment_ids.ids)],
            'vendor_id': self.vendor_id.id,
            'vendor_contact': self.vendor_contact,
            'vendor_email': self.vendor_email,
            'vendor_phone': self.vendor_phone,
            'start_date': new_start_date,
            'end_date': new_end_date,
            'contract_value': new_value,
            'currency_id': self.currency_id.id,
            'payment_terms': self.payment_terms,
            'escalation_type': self.escalation_type,
            'escalation_value': self.escalation_value,
            'renewal_reminder_days': self.renewal_reminder_days,
            'terms_conditions': self.terms_conditions,
            'parent_contract_id': self.id,
            'company_id': self.company_id.id,
        }

        renewal_contract = self.create(renewal_vals)

        # Copy exclusions
        for exclusion in self.exclusion_ids:
            exclusion.copy({'contract_id': renewal_contract.id})

        # Update current contract
        self.write({
            'state': 'renewed',
            'renewal_contract_id': renewal_contract.id
        })

        # Send notification
        self.message_post(
            body=_('Contract renewed. New contract: %s') % renewal_contract.name,
            subject=_('Contract Renewed'),
            message_type='notification'
        )

        # Return action to open the new contract
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'asset.contract',
            'res_id': renewal_contract.id,
            'view_mode': 'form',
            'target': 'current',
            'context': {'default_state': 'draft'}
        }

    def action_cancel(self):
        """Cancel the contract"""
        for record in self:
            if record.state in ['expired', 'renewed']:
                raise UserError(_('Cannot cancel expired or renewed contracts.'))

            record.write({'state': 'cancelled'})

            # Send notification
            record.message_post(
                body=_('Contract %s has been cancelled.') % record.name,
                subject=_('Contract Cancelled'),
                message_type='notification'
            )

        return True

    def action_set_to_draft(self):
        """Reset contract to draft"""
        for record in self:
            if record.state != 'cancelled':
                raise UserError(_('Only cancelled contracts can be reset to draft.'))

            record.write({'state': 'draft'})

        return True

    # ========================================
    # SMART BUTTON ACTIONS
    # ========================================
    def action_view_equipment(self):
        """View related equipment"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Equipment'),
            'res_model': 'maintenance.equipment',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.equipment_ids.ids)],
            'context': {'default_contract_id': self.id}
        }

    def action_view_maintenance_requests(self):
        """View related maintenance requests"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Maintenance Requests'),
            'res_model': 'maintenance.request',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.maintenance_request_ids.ids)],
            'context': {'default_contract_id': self.id}
        }

    def action_view_bills(self):
        """View related bills"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Contract Bills'),
            'res_model': 'asset.contract.bill',
            'view_mode': 'tree,form',
            'domain': [('contract_id', '=', self.id)],
            'context': {'default_contract_id': self.id}
        }

    # ========================================
    # CRON METHODS
    # ========================================
    @api.model
    def _cron_check_expiry(self):
        """Scheduled action to check expiring contracts and send notifications"""
        today = fields.Date.today()

        # Find contracts expiring soon
        expiring_contracts = self.search([
            ('state', '=', 'active'),
            ('is_expiring_soon', '=', True)
        ])

        for contract in expiring_contracts:
            # Send reminder notification
            contract.activity_schedule(
                'mail.mail_activity_data_todo',
                date_deadline=contract.end_date - timedelta(days=7),
                summary=_('Contract Renewal Reminder'),
                note=_('Contract %s is expiring on %s. Please initiate renewal process.') % (
                    contract.name, contract.end_date
                ),
                user_id=self.env.user.id
            )

            # Post message
            contract.message_post(
                body=_('Contract expiring in %d days. Please review and renew if required.') % contract.days_to_expiry,
                subject=_('Contract Expiry Reminder'),
                message_type='notification'
            )

        # Auto-expire contracts
        expired_contracts = self.search([
            ('state', '=', 'active'),
            ('end_date', '<', today)
        ])

        for contract in expired_contracts:
            contract.action_expire()

        return True

    # ========================================
    # HELPER METHODS
    # ========================================
    def _update_equipment_contract(self):
        """Update equipment with contract information"""
        for record in self:
            if record.equipment_ids:
                # Update equipment records if the model has contract_id field
                try:
                    record.equipment_ids.write({'contract_id': record.id})
                except:
                    pass  # Field might not exist in maintenance.equipment

    def _update_equipment_on_expiry(self):
        """Clear contract information from equipment on expiry"""
        for record in self:
            if record.equipment_ids:
                try:
                    record.equipment_ids.filtered(
                        lambda e: e.contract_id == record
                    ).write({'contract_id': False})
                except:
                    pass  # Field might not exist in maintenance.equipment


class AssetContractExclusion(models.Model):
    _name = 'asset.contract.exclusion'
    _description = 'Asset Contract Exclusion'
    _order = 'sequence, name'

    sequence = fields.Integer(
        string='Sequence',
        default=10
    )
    name = fields.Char(
        string='Exclusion Item',
        required=True
    )
    description = fields.Text(
        string='Description'
    )
    contract_id = fields.Many2one(
        comodel_name='asset.contract',
        string='Contract',
        required=True,
        ondelete='cascade'
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        related='contract_id.company_id',
        store=True,
        readonly=True
    )


class AssetContractBill(models.Model):
    _name = 'asset.contract.bill'
    _description = 'Asset Contract Bill'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'bill_date desc, name'
    _rec_name = 'name'

    name = fields.Char(
        string='Bill Reference',
        required=True,
        copy=False,
        readonly=True,
        default='New',
        tracking=True
    )
    bill_number = fields.Char(
        string='Bill Number',
        required=True,
        tracking=True,
        help='Vendor bill number'
    )
    bill_date = fields.Date(
        string='Bill Date',
        required=True,
        default=fields.Date.today,
        tracking=True
    )
    amount = fields.Monetary(
        string='Amount',
        currency_field='currency_id',
        required=True,
        tracking=True
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency',
        related='contract_id.currency_id',
        store=True,
        readonly=True
    )
    period_from = fields.Date(
        string='Period From',
        required=True,
        tracking=True
    )
    period_to = fields.Date(
        string='Period To',
        required=True,
        tracking=True
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('submitted', 'Submitted'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
            ('paid', 'Paid')
        ],
        string='Status',
        default='draft',
        required=True,
        tracking=True
    )
    contract_id = fields.Many2one(
        comodel_name='asset.contract',
        string='Contract',
        required=True,
        ondelete='cascade',
        tracking=True
    )
    submitted_date = fields.Date(
        string='Submitted Date',
        readonly=True,
        tracking=True
    )
    approved_date = fields.Date(
        string='Approved Date',
        readonly=True,
        tracking=True
    )
    approved_by = fields.Many2one(
        comodel_name='res.users',
        string='Approved By',
        readonly=True,
        tracking=True
    )
    notes = fields.Text(
        string='Notes'
    )
    attachment_ids = fields.Many2many(
        comodel_name='ir.attachment',
        relation='asset_contract_bill_attachment_rel',
        column1='bill_id',
        column2='attachment_id',
        string='Attachments'
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        related='contract_id.company_id',
        store=True,
        readonly=True
    )

    # ========================================
    # CONSTRAINTS
    # ========================================
    @api.constrains('period_from', 'period_to')
    def _check_period_dates(self):
        for record in self:
            if record.period_from and record.period_to:
                if record.period_from > record.period_to:
                    raise ValidationError(_('Period To date must be after Period From date.'))

    @api.constrains('amount')
    def _check_amount(self):
        for record in self:
            if record.amount <= 0:
                raise ValidationError(_('Bill amount must be greater than zero.'))

    # ========================================
    # CRUD METHODS
    # ========================================
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('asset.contract.bill') or 'New'
        return super().create(vals_list)

    # ========================================
    # ACTION METHODS
    # ========================================
    def action_submit(self):
        """Submit bill for approval"""
        for record in self:
            if record.state != 'draft':
                raise UserError(_('Only draft bills can be submitted.'))

            record.write({
                'state': 'submitted',
                'submitted_date': fields.Date.today()
            })

            # Send notification
            record.message_post(
                body=_('Bill %s has been submitted for approval.') % record.name,
                subject=_('Bill Submitted'),
                message_type='notification'
            )

        return True

    def action_approve(self):
        """Approve bill"""
        for record in self:
            if record.state != 'submitted':
                raise UserError(_('Only submitted bills can be approved.'))

            record.write({
                'state': 'approved',
                'approved_date': fields.Date.today(),
                'approved_by': self.env.user.id
            })

            # Send notification
            record.message_post(
                body=_('Bill %s has been approved by %s.') % (record.name, self.env.user.name),
                subject=_('Bill Approved'),
                message_type='notification'
            )

        return True

    def action_reject(self):
        """Reject bill"""
        for record in self:
            if record.state != 'submitted':
                raise UserError(_('Only submitted bills can be rejected.'))

            record.write({'state': 'rejected'})

            # Send notification
            record.message_post(
                body=_('Bill %s has been rejected.') % record.name,
                subject=_('Bill Rejected'),
                message_type='notification'
            )

        return True

    def action_mark_paid(self):
        """Mark bill as paid"""
        for record in self:
            if record.state != 'approved':
                raise UserError(_('Only approved bills can be marked as paid.'))

            record.write({'state': 'paid'})

            # Send notification
            record.message_post(
                body=_('Bill %s has been marked as paid.') % record.name,
                subject=_('Bill Paid'),
                message_type='notification'
            )

        return True

    def action_reset_to_draft(self):
        """Reset bill to draft"""
        for record in self:
            if record.state not in ['rejected', 'submitted']:
                raise UserError(_('Only rejected or submitted bills can be reset to draft.'))

            record.write({
                'state': 'draft',
                'submitted_date': False,
                'approved_date': False,
                'approved_by': False
            })

        return True
