# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import datetime


class AssetHandover(models.Model):
    """Asset Handover Form for CAPEX Equipment Installation"""
    _name = 'asset.handover'
    _description = 'Asset Handover Form'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'handover_date desc, id desc'
    _rec_name = 'name'

    # ========================================
    # 1. BASIC INFO
    # ========================================
    name = fields.Char(
        string='Handover Reference',
        required=True,
        readonly=True,
        default='New',
        copy=False,
        tracking=True,
        help='Auto-generated sequence number for handover form'
    )

    equipment_id = fields.Many2one(
        comodel_name='maintenance.equipment',
        string='Equipment',
        required=True,
        ondelete='restrict',
        tracking=True,
        index=True,
        help='Equipment being handed over'
    )

    installation_request_id = fields.Many2one(
        comodel_name='maintenance.request',
        string='Installation Work Order',
        ondelete='set null',
        tracking=True,
        help='Reference to the installation work order if applicable'
    )

    # ========================================
    # 2. ASSET DETAILS (Related from Equipment)
    # ========================================
    asset_name = fields.Char(
        string='Asset Name',
        related='equipment_id.name',
        store=True,
        readonly=True,
        help='Name of the equipment'
    )

    asset_classification = fields.Selection(
        string='Asset Classification',
        related='equipment_id.category_id.asset_classification',
        store=True,
        readonly=True,
        help='Classification of the asset (Diagnostic, Therapeutic, Life Support, etc.)'
    )

    make = fields.Char(
        string='Make',
        related='equipment_id.make',
        store=True,
        readonly=True,
        help='Manufacturer/Make of the equipment'
    )

    model = fields.Char(
        string='Model',
        related='equipment_id.model',
        store=True,
        readonly=True,
        help='Model number of the equipment'
    )

    serial_no = fields.Char(
        string='Serial Number',
        related='equipment_id.serial_no',
        store=True,
        readonly=True,
        help='Serial number of the equipment'
    )

    mrp = fields.Monetary(
        string='MRP',
        related='equipment_id.mrp',
        store=True,
        readonly=True,
        help='Maximum Retail Price'
    )

    purchase_cost = fields.Monetary(
        string='Purchase Cost',
        related='equipment_id.cost',
        store=True,
        readonly=True,
        help='Actual purchase cost of the equipment'
    )

    vendor_id = fields.Many2one(
        comodel_name='res.partner',
        string='Vendor',
        related='equipment_id.vendor_id',
        store=True,
        readonly=True,
        help='Vendor/Supplier of the equipment'
    )

    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
        help='Currency for monetary fields'
    )

    # ========================================
    # 3. HANDOVER LOCATION
    # ========================================
    handover_date = fields.Date(
        string='Handover Date',
        default=fields.Date.context_today,
        required=True,
        tracking=True,
        help='Date when the equipment is handed over'
    )

    branch_id = fields.Many2one(
        comodel_name='hospital.branch',
        string='Branch',
        tracking=True,
        help='Hospital branch where equipment is installed'
    )

    block_id = fields.Many2one(
        comodel_name='hospital.block',
        string='Block',
        tracking=True,
        domain="[('branch_id', '=', branch_id)]",
        help='Block within the branch'
    )

    floor_id = fields.Many2one(
        comodel_name='hospital.floor',
        string='Floor',
        tracking=True,
        domain="[('block_id', '=', block_id)]",
        help='Floor within the block'
    )

    department_id = fields.Many2one(
        comodel_name='hospital.department',
        string='Department',
        required=True,
        tracking=True,
        help='Department where equipment is installed'
    )

    location_id = fields.Many2one(
        comodel_name='main.location',
        string='Specific Location',
        tracking=True,
        domain="[('department_id', '=', department_id)]",
        help='Specific location within the department (Ward/Room/OT)'
    )

    # ========================================
    # 4. ACCESSORIES & COMPONENTS
    # ========================================
    accessory_ids = fields.One2many(
        comodel_name='asset.handover.accessory',
        inverse_name='handover_id',
        string='Accessories',
        help='List of accessories handed over with the equipment'
    )

    probe_ids = fields.One2many(
        comodel_name='asset.handover.probe',
        inverse_name='handover_id',
        string='Probes',
        help='List of probes handed over with the equipment'
    )

    consumable_ids = fields.One2many(
        comodel_name='asset.handover.consumable',
        inverse_name='handover_id',
        string='Consumables',
        help='List of consumables handed over with the equipment'
    )

    accessory_count = fields.Integer(
        string='Accessory Count',
        compute='_compute_component_counts',
        store=True,
        help='Total number of accessories'
    )

    probe_count = fields.Integer(
        string='Probe Count',
        compute='_compute_component_counts',
        store=True,
        help='Total number of probes'
    )

    consumable_count = fields.Integer(
        string='Consumable Count',
        compute='_compute_component_counts',
        store=True,
        help='Total number of consumables'
    )

    # ========================================
    # 5. SCHEDULES
    # ========================================
    pms_schedule = fields.Text(
        string='PMS Schedule',
        help='Preventive Maintenance Schedule details'
    )

    calibration_schedule = fields.Text(
        string='Calibration Schedule',
        help='Calibration schedule for IMD/IMTE equipment'
    )

    warranty_start_date = fields.Date(
        string='Warranty Start Date',
        tracking=True,
        help='Date when warranty period starts'
    )

    warranty_end_date = fields.Date(
        string='Warranty End Date',
        tracking=True,
        help='Date when warranty period ends'
    )

    warranty_duration = fields.Integer(
        string='Warranty Duration (Months)',
        compute='_compute_warranty_duration',
        store=True,
        help='Warranty duration in months'
    )

    contract_type = fields.Selection(
        selection=[
            ('bme', 'BME Maintained'),
            ('amc', 'Annual Maintenance Contract'),
            ('cmc', 'Comprehensive Maintenance Contract'),
            ('rental', 'Rental Equipment'),
        ],
        string='Contract Type',
        tracking=True,
        help='Type of maintenance contract'
    )

    contract_start_date = fields.Date(
        string='Contract Start Date',
        tracking=True,
        help='Date when contract period starts'
    )

    contract_end_date = fields.Date(
        string='Contract End Date',
        tracking=True,
        help='Date when contract period ends'
    )

    contract_duration = fields.Integer(
        string='Contract Duration (Months)',
        compute='_compute_contract_duration',
        store=True,
        help='Contract duration in months'
    )

    # ========================================
    # 6. BME MANAGER ACKNOWLEDGEMENT
    # ========================================
    bme_manager_id = fields.Many2one(
        comodel_name='res.users',
        string='BME Manager',
        tracking=True,
        help='BME Manager who acknowledges the handover'
    )

    bme_acknowledged = fields.Boolean(
        string='BME Acknowledged',
        default=False,
        tracking=True,
        help='Indicates if BME Manager has acknowledged'
    )

    bme_ack_date = fields.Datetime(
        string='BME Acknowledgement Date',
        readonly=True,
        tracking=True,
        help='Date and time when BME Manager acknowledged'
    )

    bme_remarks = fields.Text(
        string='BME Remarks',
        help='Remarks from BME Manager'
    )

    # ========================================
    # 7. END USER ACKNOWLEDGEMENT
    # ========================================
    end_user_id = fields.Many2one(
        comodel_name='res.users',
        string='End User (Incharge)',
        tracking=True,
        help='End user who will be using the equipment'
    )

    end_user_acknowledged = fields.Boolean(
        string='End User Acknowledged',
        default=False,
        tracking=True,
        help='Indicates if End User has acknowledged'
    )

    end_user_ack_date = fields.Datetime(
        string='End User Acknowledgement Date',
        readonly=True,
        tracking=True,
        help='Date and time when End User acknowledged'
    )

    end_user_remarks = fields.Text(
        string='End User Remarks',
        help='Remarks from End User'
    )

    # ========================================
    # 8. HOD ACKNOWLEDGEMENT
    # ========================================
    hod_id = fields.Many2one(
        comodel_name='res.users',
        string='Department HOD',
        tracking=True,
        help='Head of Department who approves the handover'
    )

    hod_acknowledged = fields.Boolean(
        string='HOD Acknowledged',
        default=False,
        tracking=True,
        help='Indicates if HOD has acknowledged'
    )

    hod_ack_date = fields.Datetime(
        string='HOD Acknowledgement Date',
        readonly=True,
        tracking=True,
        help='Date and time when HOD acknowledged'
    )

    hod_remarks = fields.Text(
        string='HOD Remarks',
        help='Remarks from HOD'
    )

    # ========================================
    # 9. STATE
    # ========================================
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('pending_bme', 'Pending BME Acknowledgement'),
            ('pending_user', 'Pending End User Acknowledgement'),
            ('pending_hod', 'Pending HOD Acknowledgement'),
            ('completed', 'Completed'),
        ],
        string='Status',
        default='draft',
        required=True,
        tracking=True,
        help='Current status of the handover process'
    )

    # ========================================
    # ADDITIONAL FIELDS
    # ========================================
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True,
        help='Company owning this handover'
    )

    notes = fields.Text(
        string='Additional Notes',
        help='Any additional notes or instructions'
    )

    active = fields.Boolean(
        string='Active',
        default=True,
        help='Set to False to archive the record'
    )

    # ========================================
    # COMPUTED FIELDS
    # ========================================
    @api.depends('accessory_ids', 'probe_ids', 'consumable_ids')
    def _compute_component_counts(self):
        """Compute the count of accessories, probes, and consumables"""
        for record in self:
            record.accessory_count = len(record.accessory_ids)
            record.probe_count = len(record.probe_ids)
            record.consumable_count = len(record.consumable_ids)

    @api.depends('warranty_start_date', 'warranty_end_date')
    def _compute_warranty_duration(self):
        """Compute warranty duration in months"""
        for record in self:
            if record.warranty_start_date and record.warranty_end_date:
                delta = record.warranty_end_date - record.warranty_start_date
                record.warranty_duration = int(delta.days / 30)
            else:
                record.warranty_duration = 0

    @api.depends('contract_start_date', 'contract_end_date')
    def _compute_contract_duration(self):
        """Compute contract duration in months"""
        for record in self:
            if record.contract_start_date and record.contract_end_date:
                delta = record.contract_end_date - record.contract_start_date
                record.contract_duration = int(delta.days / 30)
            else:
                record.contract_duration = 0

    # ========================================
    # CONSTRAINTS
    # ========================================
    @api.constrains('warranty_start_date', 'warranty_end_date')
    def _check_warranty_dates(self):
        """Validate warranty dates"""
        for record in self:
            if record.warranty_start_date and record.warranty_end_date:
                if record.warranty_end_date < record.warranty_start_date:
                    raise ValidationError(_('Warranty End Date cannot be before Warranty Start Date.'))

    @api.constrains('contract_start_date', 'contract_end_date')
    def _check_contract_dates(self):
        """Validate contract dates"""
        for record in self:
            if record.contract_start_date and record.contract_end_date:
                if record.contract_end_date < record.contract_start_date:
                    raise ValidationError(_('Contract End Date cannot be before Contract Start Date.'))

    # ========================================
    # ORM METHODS
    # ========================================
    @api.model_create_multi
    def create(self, vals_list):
        """Override create to auto-generate sequence"""
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('asset.handover') or 'New'
        return super(AssetHandover, self).create(vals_list)

    def write(self, vals):
        """Override write to handle state changes"""
        result = super(AssetHandover, self).write(vals)

        # Update equipment location when handover is completed
        if vals.get('state') == 'completed':
            for record in self:
                if record.equipment_id:
                    location_vals = {}
                    if record.branch_id:
                        location_vals['branch_id'] = record.branch_id.id
                    if record.block_id:
                        location_vals['block_id'] = record.block_id.id
                    if record.floor_id:
                        location_vals['floor_id'] = record.floor_id.id
                    if record.department_id:
                        location_vals['department_id'] = record.department_id.id
                    if record.location_id:
                        location_vals['location_id'] = record.location_id.id

                    if location_vals:
                        record.equipment_id.write(location_vals)

        return result

    def unlink(self):
        """Prevent deletion of non-draft handovers"""
        for record in self:
            if record.state != 'draft':
                raise UserError(_('You cannot delete a handover that is not in Draft state.'))
        return super(AssetHandover, self).unlink()

    # ========================================
    # ACTION METHODS
    # ========================================
    def action_submit(self):
        """Submit handover for BME acknowledgement"""
        for record in self:
            if not record.equipment_id:
                raise UserError(_('Please select an equipment before submitting.'))
            if not record.department_id:
                raise UserError(_('Please select a department before submitting.'))

            record.write({
                'state': 'pending_bme'
            })

            # Send notification to BME Manager
            if record.bme_manager_id:
                record._send_notification(
                    user=record.bme_manager_id,
                    subject=_('Asset Handover Pending Your Acknowledgement'),
                    message=_(
                        'Asset Handover %s for equipment %s is pending your acknowledgement.'
                    ) % (record.name, record.equipment_id.name)
                )

            # Post message in chatter
            record.message_post(
                body=_('Handover submitted for BME acknowledgement.'),
                subject=_('Handover Submitted')
            )

    def action_bme_acknowledge(self):
        """BME Manager acknowledges the handover"""
        for record in self:
            if record.state != 'pending_bme':
                raise UserError(_('Only handovers in Pending BME state can be acknowledged by BME.'))

            record.write({
                'state': 'pending_user',
                'bme_acknowledged': True,
                'bme_ack_date': fields.Datetime.now(),
                'bme_manager_id': self.env.user.id if not record.bme_manager_id else record.bme_manager_id.id,
            })

            # Send notification to End User
            if record.end_user_id:
                record._send_notification(
                    user=record.end_user_id,
                    subject=_('Asset Handover Pending Your Acknowledgement'),
                    message=_(
                        'Asset Handover %s for equipment %s is pending your acknowledgement.'
                    ) % (record.name, record.equipment_id.name)
                )

            # Post message in chatter
            record.message_post(
                body=_('Acknowledged by BME Manager: %s') % self.env.user.name,
                subject=_('BME Acknowledgement')
            )

    def action_user_acknowledge(self):
        """End User acknowledges the handover"""
        for record in self:
            if record.state != 'pending_user':
                raise UserError(_('Only handovers in Pending End User state can be acknowledged by user.'))

            record.write({
                'state': 'pending_hod',
                'end_user_acknowledged': True,
                'end_user_ack_date': fields.Datetime.now(),
                'end_user_id': self.env.user.id if not record.end_user_id else record.end_user_id.id,
            })

            # Send notification to HOD
            if record.hod_id:
                record._send_notification(
                    user=record.hod_id,
                    subject=_('Asset Handover Pending Your Acknowledgement'),
                    message=_(
                        'Asset Handover %s for equipment %s is pending your final acknowledgement.'
                    ) % (record.name, record.equipment_id.name)
                )

            # Post message in chatter
            record.message_post(
                body=_('Acknowledged by End User: %s') % self.env.user.name,
                subject=_('End User Acknowledgement')
            )

    def action_hod_acknowledge(self):
        """HOD acknowledges and completes the handover"""
        for record in self:
            if record.state != 'pending_hod':
                raise UserError(_('Only handovers in Pending HOD state can be acknowledged by HOD.'))

            record.write({
                'state': 'completed',
                'hod_acknowledged': True,
                'hod_ack_date': fields.Datetime.now(),
                'hod_id': self.env.user.id if not record.hod_id else record.hod_id.id,
            })

            # Post message in chatter
            record.message_post(
                body=_('Acknowledged by HOD: %s. Handover completed successfully.') % self.env.user.name,
                subject=_('HOD Acknowledgement - Handover Completed')
            )

            # Send completion notification to all stakeholders
            stakeholders = [record.bme_manager_id, record.end_user_id, record.hod_id]
            for user in stakeholders:
                if user:
                    record._send_notification(
                        user=user,
                        subject=_('Asset Handover Completed'),
                        message=_(
                            'Asset Handover %s for equipment %s has been completed successfully.'
                        ) % (record.name, record.equipment_id.name)
                    )

    def action_reset_to_draft(self):
        """Reset handover to draft state"""
        for record in self:
            if record.state == 'completed':
                raise UserError(_('Cannot reset a completed handover to draft.'))

            record.write({
                'state': 'draft',
                'bme_acknowledged': False,
                'bme_ack_date': False,
                'end_user_acknowledged': False,
                'end_user_ack_date': False,
                'hod_acknowledged': False,
                'hod_ack_date': False,
            })

            # Post message in chatter
            record.message_post(
                body=_('Handover reset to draft by %s.') % self.env.user.name,
                subject=_('Reset to Draft')
            )

    # ========================================
    # NOTIFICATION METHODS
    # ========================================
    def _send_notification(self, user, subject, message):
        """Send notification to user via Odoo activity/message"""
        self.ensure_one()

        if not user:
            return

        # Create activity for the user
        self.activity_schedule(
            activity_type_id=self.env.ref('mail.mail_activity_data_todo').id,
            user_id=user.id,
            summary=subject,
            note=message,
        )

        # Also send internal message
        self.message_post(
            body=message,
            subject=subject,
            partner_ids=[user.partner_id.id],
            message_type='notification',
            subtype_xmlid='mail.mt_comment',
        )

    # ========================================
    # UTILITY METHODS
    # ========================================
    def name_get(self):
        """Custom name display"""
        result = []
        for record in self:
            name = record.name
            if record.equipment_id:
                name = f"{record.name} - {record.equipment_id.name}"
            result.append((record.id, name))
        return result


# ============================================
# SUB-MODELS: ACCESSORIES, PROBES, CONSUMABLES
# ============================================

class AssetHandoverAccessory(models.Model):
    """Accessories handed over with the equipment"""
    _name = 'asset.handover.accessory'
    _description = 'Asset Handover Accessory'
    _order = 'sequence, id'

    sequence = fields.Integer(
        string='Sequence',
        default=10,
        help='Sequence for ordering'
    )

    handover_id = fields.Many2one(
        comodel_name='asset.handover',
        string='Handover',
        required=True,
        ondelete='cascade',
        index=True,
        help='Related handover form'
    )

    name = fields.Char(
        string='Accessory Name',
        required=True,
        help='Name of the accessory'
    )

    quantity = fields.Integer(
        string='Quantity',
        default=1,
        required=True,
        help='Number of units'
    )

    serial_no = fields.Char(
        string='Serial Number',
        help='Serial number of the accessory if applicable'
    )

    remarks = fields.Text(
        string='Remarks',
        help='Additional remarks or notes'
    )

    @api.constrains('quantity')
    def _check_quantity(self):
        """Validate quantity"""
        for record in self:
            if record.quantity < 1:
                raise ValidationError(_('Quantity must be at least 1.'))


class AssetHandoverProbe(models.Model):
    """Probes handed over with the equipment"""
    _name = 'asset.handover.probe'
    _description = 'Asset Handover Probe'
    _order = 'sequence, id'

    sequence = fields.Integer(
        string='Sequence',
        default=10,
        help='Sequence for ordering'
    )

    handover_id = fields.Many2one(
        comodel_name='asset.handover',
        string='Handover',
        required=True,
        ondelete='cascade',
        index=True,
        help='Related handover form'
    )

    name = fields.Char(
        string='Probe Name',
        required=True,
        help='Name/Type of the probe'
    )

    quantity = fields.Integer(
        string='Quantity',
        default=1,
        required=True,
        help='Number of units'
    )

    serial_no = fields.Char(
        string='Serial Number',
        help='Serial number of the probe if applicable'
    )

    remarks = fields.Text(
        string='Remarks',
        help='Additional remarks or notes'
    )

    @api.constrains('quantity')
    def _check_quantity(self):
        """Validate quantity"""
        for record in self:
            if record.quantity < 1:
                raise ValidationError(_('Quantity must be at least 1.'))


class AssetHandoverConsumable(models.Model):
    """Consumables handed over with the equipment"""
    _name = 'asset.handover.consumable'
    _description = 'Asset Handover Consumable'
    _order = 'sequence, id'

    sequence = fields.Integer(
        string='Sequence',
        default=10,
        help='Sequence for ordering'
    )

    handover_id = fields.Many2one(
        comodel_name='asset.handover',
        string='Handover',
        required=True,
        ondelete='cascade',
        index=True,
        help='Related handover form'
    )

    name = fields.Char(
        string='Consumable Name',
        required=True,
        help='Name/Type of the consumable'
    )

    quantity = fields.Integer(
        string='Quantity',
        default=1,
        required=True,
        help='Number of units'
    )

    remarks = fields.Text(
        string='Remarks',
        help='Additional remarks or notes (expiry date, batch number, etc.)'
    )

    @api.constrains('quantity')
    def _check_quantity(self):
        """Validate quantity"""
        for record in self:
            if record.quantity < 1:
                raise ValidationError(_('Quantity must be at least 1.'))
