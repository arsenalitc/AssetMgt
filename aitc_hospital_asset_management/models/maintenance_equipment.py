# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import logging
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


class MaintenanceEquipment(models.Model):
    """Hospital Asset Management - Extended Equipment Model"""
    _inherit = 'maintenance.equipment'
    _rec_name = 'name'

    # =========================================================================
    # FIELDS FROM mm_maintenance MODULE (BASE IMPLEMENTATION)
    # =========================================================================

    # Override maintenance_count to exclude archived records
    maintenance_count = fields.Integer(
        compute='_compute_maintenance_count',
        string='Maintenance Count',
        store=True
    )

    barcode = fields.Char(
        string='QR Code',
        tracking=True
    )
    cell_id = fields.Many2one(
        'main.cell',
        string='Cell No',
        tracking=True
    )
    division_id = fields.Many2one(
        'main.division',
        string='Division',
        tracking=True
    )
    plant_id = fields.Many2one(
        'main.plant',
        string='Plant',
        tracking=True
    )
    equip_type = fields.Selection(
        [
            ('equipment', 'Equipment'),
            ('tools', 'Tools'),
            ('imd', 'IMD'),
            ('building', 'Building'),
            ('it', 'IT')
        ],
        string='Equipment Type',
        default='equipment',
        required=True,
        tracking=True
    )
    group = fields.Many2one(
        'main.group',
        string='Group',
        tracking=True
    )
    next_action_date = fields.Date(
        string='Date of the next preventive maintenance',
        readonly=False,
        tracking=True
    )

    # IT/Asset fields from mm_maintenance
    asset_used_by = fields.Char(
        string='Asset Used By',
        tracking=True
    )
    make = fields.Char(
        string='Make',
        tracking=True
    )
    model = fields.Char(
        string='Model',
        tracking=True
    )
    asset_name = fields.Char(
        string='Asset Name',
        tracking=True
    )
    serial_mo = fields.Char(
        string='Serial No',
        tracking=True
    )
    mat_code = fields.Char(
        string='Material Code',
        tracking=True
    )
    total_hours = fields.Integer(
        string="Total Hours",
        tracking=True
    )
    period = fields.Integer(
        string='Days between each preventive maintenance',
        tracking=True
    )
    maintenance_duration = fields.Float(
        string='Maintenance Duration',
        help='Maintenance duration in hours',
        tracking=True
    )
    critical_type_sel = fields.Selection(
        [
            ('critical', 'Critical'),
            ('medium', 'Medium'),
            ('normal', 'Normal')
        ],
        string='Critical Type',
        tracking=True
    )

    # =========================================================================
    # 1. ASSET CLASSIFICATION
    # =========================================================================

    asset_classification = fields.Selection(
        [
            ('diagnostic', 'Diagnostic'),
            ('therapeutic', 'Therapeutic'),
            ('life_support', 'Life Support'),
            ('monitoring', 'Monitoring'),
            ('laboratory', 'Laboratory'),
            ('imaging', 'Imaging'),
            ('surgical', 'Surgical'),
            ('other', 'Other')
        ],
        string='Asset Classification',
        tracking=True,
        help='Classification of medical equipment based on clinical function'
    )

    # =========================================================================
    # 2. HOSPITAL LOCATION HIERARCHY
    # =========================================================================

    branch_id = fields.Many2one(
        'hospital.branch',
        string='Branch',
        tracking=True,
        ondelete='restrict',
        help='Hospital branch where the equipment is located'
    )
    block_id = fields.Many2one(
        'hospital.block',
        string='Block',
        tracking=True,
        ondelete='restrict',
        help='Building block within the branch'
    )
    floor_id = fields.Many2one(
        'hospital.floor',
        string='Floor',
        tracking=True,
        ondelete='restrict',
        help='Floor within the block'
    )
    department_id = fields.Many2one(
        'hospital.department',
        string='Department',
        tracking=True,
        ondelete='restrict',
        help='Department responsible for the equipment'
    )
    ward_id = fields.Many2one(
        'hospital.ward',
        string='Ward',
        tracking=True,
        ondelete='restrict',
        help='Specific ward where equipment is located'
    )

    # =========================================================================
    # 3. PURCHASE & FINANCIAL
    # =========================================================================

    purchase_date = fields.Date(
        string='Purchase Date',
        tracking=True,
        help='Date when the equipment was purchased'
    )
    purchase_order_ref = fields.Char(
        string='Purchase Order Reference',
        tracking=True,
        help='PO number or reference'
    )
    invoice_ref = fields.Char(
        string='Invoice Reference',
        tracking=True,
        help='Invoice number or reference'
    )
    mrp = fields.Monetary(
        string='MRP',
        currency_field='currency_id',
        tracking=True,
        help='Maximum Retail Price'
    )
    purchase_cost = fields.Monetary(
        string='Purchase Cost',
        currency_field='currency_id',
        tracking=True,
        help='Actual purchase cost of the equipment'
    )
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
        required=True
    )
    vendor_id = fields.Many2one(
        'res.partner',
        string='Vendor',
        tracking=True,
        domain=[('supplier_rank', '>', 0)],
        help='Supplier/Vendor of the equipment'
    )

    # =========================================================================
    # 4. WARRANTY
    # =========================================================================

    warranty_start_date = fields.Date(
        string='Warranty Start Date',
        tracking=True,
        help='Start date of warranty period'
    )
    warranty_end_date = fields.Date(
        string='Warranty End Date',
        tracking=True,
        help='End date of warranty period'
    )
    warranty_status = fields.Selection(
        [
            ('under_warranty', 'Under Warranty'),
            ('expired', 'Expired'),
            ('not_applicable', 'Not Applicable')
        ],
        string='Warranty Status',
        compute='_compute_warranty_status',
        store=True,
        tracking=True,
        help='Current warranty status based on warranty dates'
    )

    # =========================================================================
    # 5. CONTRACT STATUS
    # =========================================================================

    contract_status = fields.Selection(
        [
            ('warranty', 'Warranty'),
            ('amc', 'AMC (Annual Maintenance Contract)'),
            ('cmc', 'CMC (Comprehensive Maintenance Contract)'),
            ('bme', 'BME (Biomedical Engineering)'),
            ('rental', 'Rental'),
            ('condemned', 'Condemned')
        ],
        string='Contract Status',
        compute='_compute_contract_status',
        store=True,
        tracking=True,
        help='Current maintenance contract status'
    )
    current_contract_id = fields.Many2one(
        'asset.contract',
        string='Current Contract',
        compute='_compute_contract_status',
        store=False,
        help='Currently active contract for this equipment'
    )

    # =========================================================================
    # 6. INSTALLATION
    # =========================================================================

    registration_date = fields.Date(
        string='Registration Date',
        tracking=True,
        help='Date when equipment was registered in the system'
    )
    installation_date = fields.Date(
        string='Installation Date',
        tracking=True,
        help='Date when equipment was installed and commissioned'
    )
    installation_request_id = fields.Many2one(
        'maintenance.request',
        string='Installation Request',
        tracking=True,
        help='Work order for equipment installation'
    )
    handover_id = fields.Many2one(
        'asset.handover',
        string='Handover',
        tracking=True,
        help='Reference to handover document'
    )

    # =========================================================================
    # 7. SUB-ASSET HIERARCHY
    # =========================================================================

    parent_equipment_id = fields.Many2one(
        'maintenance.equipment',
        string='Parent Equipment',
        tracking=True,
        ondelete='restrict',
        help='Main equipment (for sub-assets and accessories)'
    )
    child_equipment_ids = fields.One2many(
        'maintenance.equipment',
        'parent_equipment_id',
        string='Sub-Assets/Accessories',
        help='Components and accessories of this equipment'
    )

    # =========================================================================
    # 8. CALIBRATION (FOR IMD)
    # =========================================================================

    last_calibration_date = fields.Date(
        string='Last Calibration Date',
        tracking=True,
        help='Date of last calibration (for IMD equipment)'
    )
    next_calibration_date = fields.Date(
        string='Next Calibration Date',
        tracking=True,
        help='Due date for next calibration'
    )
    calibration_frequency = fields.Integer(
        string='Calibration Frequency (Months)',
        tracking=True,
        help='Number of months between calibrations'
    )
    calibration_agency = fields.Char(
        string='Calibration Agency',
        tracking=True,
        help='Name of authorized calibration agency'
    )
    calibration_certificate = fields.Binary(
        string='Calibration Certificate',
        attachment=True,
        help='Upload calibration certificate'
    )
    calibration_certificate_no = fields.Char(
        string='Calibration Certificate Number',
        tracking=True,
        help='Certificate reference number'
    )

    # =========================================================================
    # 9. STATUTORY COMPLIANCE
    # =========================================================================

    statutory_type = fields.Selection(
        [
            ('aerb', 'AERB (Atomic Energy Regulatory Board)'),
            ('pndt', 'PNDT (Pre-Natal Diagnostic Techniques)'),
            ('blood_bank', 'Blood Bank License'),
            ('none', 'None')
        ],
        string='Statutory Type',
        default='none',
        tracking=True,
        help='Type of statutory compliance required'
    )
    statutory_license_no = fields.Char(
        string='Statutory License Number',
        tracking=True,
        help='License number for statutory compliance'
    )
    statutory_expiry_date = fields.Date(
        string='Statutory Expiry Date',
        tracking=True,
        help='Expiry date of statutory license'
    )
    statutory_document = fields.Binary(
        string='Statutory Document',
        attachment=True,
        help='Upload statutory compliance document'
    )

    # =========================================================================
    # 10. CONDEMNATION
    # =========================================================================

    is_condemned = fields.Boolean(
        string='Is Condemned',
        default=False,
        tracking=True,
        help='Equipment is condemned and cannot be used'
    )
    condemnation_id = fields.Many2one(
        'asset.condemnation',
        string='Condemnation Record',
        tracking=True,
        ondelete='restrict',
        help='Reference to condemnation approval workflow'
    )
    condemnation_date = fields.Date(
        string='Condemnation Date',
        tracking=True,
        help='Date when equipment was condemned'
    )

    # =========================================================================
    # 11. ASSET LIFE
    # =========================================================================

    expected_life_years = fields.Integer(
        string='Expected Life (Years)',
        default=8,
        tracking=True,
        help='Expected useful life of the equipment in years'
    )
    end_of_life_date = fields.Date(
        string='End of Life Date',
        compute='_compute_end_of_life_date',
        store=True,
        help='Calculated end of life date based on purchase/installation date'
    )

    # =========================================================================
    # SQL CONSTRAINTS
    # =========================================================================

    _sql_constraints = [
        ('name_unique', 'UNIQUE (name)', 'Equipment name/number must be unique!'),
        ('barcode_unique', 'UNIQUE (barcode)', 'QR Code/Barcode must be unique!'),
    ]

    # =========================================================================
    # COMPUTE METHODS
    # =========================================================================

    @api.depends('maintenance_ids', 'maintenance_ids.archive')
    def _compute_maintenance_count(self):
        """Compute maintenance count excluding archived records"""
        for equipment in self:
            equipment.maintenance_count = len(
                equipment.maintenance_ids.filtered(lambda r: not r.archive)
            )

    @api.depends('warranty_start_date', 'warranty_end_date')
    def _compute_warranty_status(self):
        """Compute warranty status based on warranty dates"""
        today = fields.Date.context_today(self)
        for record in self:
            if not record.warranty_start_date or not record.warranty_end_date:
                record.warranty_status = 'not_applicable'
            elif today < record.warranty_start_date:
                record.warranty_status = 'under_warranty'
            elif record.warranty_start_date <= today <= record.warranty_end_date:
                record.warranty_status = 'under_warranty'
            elif today > record.warranty_end_date:
                record.warranty_status = 'expired'
            else:
                record.warranty_status = 'not_applicable'

    @api.depends('warranty_status', 'is_condemned')
    def _compute_contract_status(self):
        """Compute contract status based on warranty and active contracts"""
        today = fields.Date.context_today(self)
        for record in self:
            # Check if condemned first
            if record.is_condemned:
                record.contract_status = 'condemned'
                record.current_contract_id = False
                continue

            # Check if under warranty
            if record.warranty_status == 'under_warranty':
                record.contract_status = 'warranty'
                record.current_contract_id = False
                continue

            # Check for active contracts
            # Note: asset.contract model should be created separately
            active_contracts = self.env['asset.contract'].search([
                ('equipment_id', '=', record.id),
                ('state', '=', 'active'),
                ('start_date', '<=', today),
                ('end_date', '>=', today)
            ], limit=1)

            if active_contracts:
                contract = active_contracts[0]
                record.current_contract_id = contract.id
                # Map contract type to contract_status
                contract_type_mapping = {
                    'amc': 'amc',
                    'cmc': 'cmc',
                    'bme': 'bme',
                    'rental': 'rental'
                }
                record.contract_status = contract_type_mapping.get(
                    contract.contract_type, 'bme'
                )
            else:
                # Default to BME (in-house maintenance)
                record.contract_status = 'bme'
                record.current_contract_id = False

    @api.depends('purchase_date', 'installation_date', 'expected_life_years')
    def _compute_end_of_life_date(self):
        """Compute end of life date based on purchase or installation date"""
        for record in self:
            if record.expected_life_years > 0:
                # Prefer installation date, fallback to purchase date
                base_date = record.installation_date or record.purchase_date
                if base_date:
                    record.end_of_life_date = base_date + relativedelta(
                        years=record.expected_life_years
                    )
                else:
                    record.end_of_life_date = False
            else:
                record.end_of_life_date = False

    # =========================================================================
    # ONCHANGE METHODS
    # =========================================================================

    @api.onchange('warranty_start_date', 'warranty_end_date')
    def _onchange_warranty_dates(self):
        """Validate warranty dates"""
        if self.warranty_start_date and self.warranty_end_date:
            if self.warranty_end_date < self.warranty_start_date:
                return {
                    'warning': {
                        'title': _('Invalid Warranty Dates'),
                        'message': _('Warranty end date cannot be earlier than start date.')
                    }
                }

    @api.onchange('branch_id')
    def _onchange_branch_id(self):
        """Clear dependent location fields when branch changes"""
        if self.branch_id:
            # Filter blocks by branch
            return {
                'domain': {
                    'block_id': [('branch_id', '=', self.branch_id.id)],
                    'department_id': [('branch_id', '=', self.branch_id.id)]
                }
            }
        else:
            self.block_id = False
            self.floor_id = False
            self.department_id = False
            self.ward_id = False

    @api.onchange('block_id')
    def _onchange_block_id(self):
        """Clear dependent location fields when block changes"""
        if self.block_id:
            return {
                'domain': {
                    'floor_id': [('block_id', '=', self.block_id.id)]
                }
            }
        else:
            self.floor_id = False

    @api.onchange('department_id')
    def _onchange_department_id(self):
        """Filter wards by department"""
        if self.department_id:
            return {
                'domain': {
                    'ward_id': [('department_id', '=', self.department_id.id)]
                }
            }
        else:
            self.ward_id = False

    @api.onchange('floor_id')
    def _onchange_floor_id(self):
        """Filter wards by floor"""
        if self.floor_id:
            return {
                'domain': {
                    'ward_id': [('floor_id', '=', self.floor_id.id)]
                }
            }

    @api.onchange('last_calibration_date', 'calibration_frequency')
    def _onchange_calibration_date(self):
        """Auto-calculate next calibration date"""
        if self.last_calibration_date and self.calibration_frequency:
            self.next_calibration_date = self.last_calibration_date + relativedelta(
                months=self.calibration_frequency
            )

    @api.onchange('equip_type')
    def _onchange_equip_type(self):
        """Show calibration fields only for IMD equipment"""
        if self.equip_type == 'imd':
            return {
                'warning': {
                    'title': _('IMD Equipment'),
                    'message': _('Please ensure calibration details are maintained for IMD equipment.')
                }
            }

    @api.onchange('parent_equipment_id')
    def _onchange_parent_equipment(self):
        """Prevent circular references"""
        if self.parent_equipment_id:
            if self.parent_equipment_id.id == self.id:
                self.parent_equipment_id = False
                return {
                    'warning': {
                        'title': _('Invalid Parent'),
                        'message': _('Equipment cannot be its own parent.')
                    }
                }

    # =========================================================================
    # CONSTRAINT METHODS
    # =========================================================================

    @api.constrains('name')
    def _check_name_unique(self):
        """Ensure equipment name is unique"""
        for record in self:
            if record.name:
                name_counts = self.search_count([
                    ('name', '=', record.name),
                    ('id', '!=', record.id)
                ])
                if name_counts > 0:
                    raise ValidationError(_('Equipment name/number already exists!'))

    @api.constrains('barcode')
    def _check_barcode_unique(self):
        """Ensure barcode is unique if provided"""
        for record in self:
            if record.barcode:
                barcode_counts = self.search_count([
                    ('barcode', '=', record.barcode),
                    ('id', '!=', record.id)
                ])
                if barcode_counts > 0:
                    raise ValidationError(_('QR Code/Barcode already exists!'))

    @api.constrains('parent_equipment_id')
    def _check_parent_equipment_recursion(self):
        """Prevent circular references in parent-child hierarchy"""
        for record in self:
            if record.parent_equipment_id:
                if not self._check_recursion():
                    raise ValidationError(_(
                        'You cannot create recursive parent-child relationships!'
                    ))

    @api.constrains('purchase_date', 'installation_date')
    def _check_installation_date(self):
        """Ensure installation date is not before purchase date"""
        for record in self:
            if record.purchase_date and record.installation_date:
                if record.installation_date < record.purchase_date:
                    raise ValidationError(_(
                        'Installation date cannot be earlier than purchase date.'
                    ))

    @api.constrains('warranty_start_date', 'warranty_end_date')
    def _check_warranty_dates(self):
        """Validate warranty dates"""
        for record in self:
            if record.warranty_start_date and record.warranty_end_date:
                if record.warranty_end_date < record.warranty_start_date:
                    raise ValidationError(_(
                        'Warranty end date cannot be earlier than start date.'
                    ))

    @api.constrains('last_calibration_date', 'next_calibration_date')
    def _check_calibration_dates(self):
        """Validate calibration dates"""
        for record in self:
            if record.last_calibration_date and record.next_calibration_date:
                if record.next_calibration_date < record.last_calibration_date:
                    raise ValidationError(_(
                        'Next calibration date cannot be earlier than last calibration date.'
                    ))

    @api.constrains('expected_life_years')
    def _check_expected_life_years(self):
        """Ensure expected life years is positive"""
        for record in self:
            if record.expected_life_years < 0:
                raise ValidationError(_(
                    'Expected life years cannot be negative.'
                ))

    @api.constrains('mrp', 'purchase_cost')
    def _check_financial_values(self):
        """Validate financial values are non-negative"""
        for record in self:
            if record.mrp and record.mrp < 0:
                raise ValidationError(_('MRP cannot be negative.'))
            if record.purchase_cost and record.purchase_cost < 0:
                raise ValidationError(_('Purchase cost cannot be negative.'))

    # =========================================================================
    # SEARCH METHODS
    # =========================================================================

    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100, order=None):
        """Enhanced search - searches by name, location, barcode, or serial number"""
        args = args or []
        equipment_ids = []

        if name:
            # Exact match on barcode first (for QR scanner)
            equipment_ids = self._search(
                [('barcode', '=', name)] + args,
                limit=limit,
                order=order
            )

            # Try exact match on name or serial number
            if not equipment_ids:
                equipment_ids = self._search(
                    ['|', '|',
                     ('name', '=', name),
                     ('location', '=', name),
                     ('serial_mo', '=', name)] + args,
                    limit=limit,
                    order=order
                )

        # Fuzzy search if no exact match
        if not equipment_ids:
            equipment_ids = self._search(
                ['|', '|', '|',
                 ('name', operator, name),
                 ('location', operator, name),
                 ('barcode', operator, name),
                 ('serial_mo', operator, name)] + args,
                limit=limit,
                order=order
            )

        return equipment_ids

    # =========================================================================
    # ACTION METHODS
    # =========================================================================

    def action_create_condemnation_request(self):
        """Create a condemnation request for this equipment"""
        self.ensure_one()

        if self.is_condemned:
            raise UserError(_('This equipment is already condemned.'))

        # Create condemnation record
        condemnation = self.env['asset.condemnation'].create({
            'equipment_id': self.id,
            'user_id': self.env.user.id,
            'book_value': self.purchase_cost or 0.0,
        })

        return {
            'name': _('Condemnation Request'),
            'type': 'ir.actions.act_window',
            'res_model': 'asset.condemnation',
            'view_mode': 'form',
            'res_id': condemnation.id,
            'target': 'current',
        }

    def action_view_contracts(self):
        """View all contracts for this equipment"""
        self.ensure_one()

        return {
            'name': _('Contracts'),
            'type': 'ir.actions.act_window',
            'res_model': 'asset.contract',
            'view_mode': 'tree,form',
            'domain': [('equipment_id', '=', self.id)],
            'context': {'default_equipment_id': self.id},
        }

    def action_view_child_equipment(self):
        """View sub-assets/accessories of this equipment"""
        self.ensure_one()

        return {
            'name': _('Sub-Assets & Accessories'),
            'type': 'ir.actions.act_window',
            'res_model': 'maintenance.equipment',
            'view_mode': 'tree,form',
            'domain': [('parent_equipment_id', '=', self.id)],
            'context': {'default_parent_equipment_id': self.id},
        }

    # =========================================================================
    # MAINTENANCE PM SCHEDULING (FROM mm_maintenance)
    # =========================================================================

    def _create_new_request(self, date):
        """Override to add hospital-specific logging"""
        res = super()._create_new_request(date)
        _logger.debug(
            "Hospital Asset Management - Creating new maintenance request for date: %s, result: %s",
            date, res
        )
        return res

    @api.depends('maintenance_ids.close_date')
    def _compute_next_maintenance(self):
        """Compute next maintenance date based on period"""
        # Placeholder for future implementation
        pass

    def _update_next_date(self):
        """Update next preventive maintenance date"""
        current_date = fields.Datetime.now().strftime('%Y-%m-%d')
        final_date = fields.Datetime.now()
        equip = self.env['maintenance.equipment'].search([
            ('next_action_date', '=', current_date)
        ])
        for line in equip:
            last_date = final_date + timedelta(days=line.period)
            line.write({'next_action_date': last_date})
        return True

    # =========================================================================
    # CRON METHODS
    # =========================================================================

    @api.model
    def _cron_check_calibration_due(self):
        """Cron job to check equipment due for calibration"""
        today = fields.Date.context_today(self)
        due_date = today + timedelta(days=30)  # 30 days notice

        equipments = self.search([
            ('equip_type', '=', 'imd'),
            ('next_calibration_date', '<=', due_date),
            ('next_calibration_date', '>=', today)
        ])

        for equipment in equipments:
            # Create activity for calibration
            activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
            if activity_type and equipment.technician_user_id:
                equipment.activity_schedule(
                    activity_type_id=activity_type.id,
                    summary=_('Calibration Due'),
                    note=_('Equipment %s is due for calibration on %s') % (
                        equipment.name,
                        equipment.next_calibration_date
                    ),
                    user_id=equipment.technician_user_id.id,
                    date_deadline=equipment.next_calibration_date
                )

        _logger.info("Checked %d equipment for calibration due dates", len(equipments))
        return True

    @api.model
    def _cron_check_statutory_expiry(self):
        """Cron job to check statutory license expiry"""
        today = fields.Date.context_today(self)
        due_date = today + timedelta(days=60)  # 60 days notice

        equipments = self.search([
            ('statutory_type', '!=', 'none'),
            ('statutory_expiry_date', '<=', due_date),
            ('statutory_expiry_date', '>=', today)
        ])

        for equipment in equipments:
            # Create activity for statutory renewal
            activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
            if activity_type and equipment.technician_user_id:
                equipment.activity_schedule(
                    activity_type_id=activity_type.id,
                    summary=_('Statutory License Expiring'),
                    note=_('Equipment %s has statutory license expiring on %s') % (
                        equipment.name,
                        equipment.statutory_expiry_date
                    ),
                    user_id=equipment.technician_user_id.id,
                    date_deadline=equipment.statutory_expiry_date
                )

        _logger.info("Checked %d equipment for statutory license expiry", len(equipments))
        return True
