# -*- coding: utf-8 -*-
"""
Asset Consumables and Accessories Module

This module provides models for tracking:
1. Accessories - Reusable items attached to equipment (probes, cables, sensors)
2. Consumables - Single-use items used with equipment (test tubes, reagents, cartridges)
3. Consumable Usage - Track consumption history

Examples:
- Blood Gas Analyzer: Test cartridges, calibration gas, quality control solutions
- Ventilator: Breathing circuits, filters, humidifier chambers
- Ultrasound: Gel, probe covers, cleaning wipes
- Patient Monitor: ECG electrodes, SpO2 sensors, NIBP cuffs
"""

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class AssetAccessoryCategory(models.Model):
    """Category for equipment accessories"""
    _name = 'asset.accessory.category'
    _description = 'Accessory Category'
    _order = 'name'

    name = fields.Char('Category Name', required=True)
    description = fields.Text('Description')
    active = fields.Boolean('Active', default=True)


class AssetAccessory(models.Model):
    """
    Equipment Accessories - Reusable items attached to equipment

    Examples: Probes, cables, sensors, batteries, adapters
    These are typically received with the equipment and tracked for their lifecycle.
    """
    _name = 'asset.accessory'
    _description = 'Equipment Accessory'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'equipment_id, name'

    name = fields.Char('Accessory Name', required=True, tracking=True)
    equipment_id = fields.Many2one(
        'maintenance.equipment',
        string='Parent Equipment',
        required=True,
        ondelete='cascade',
        tracking=True
    )
    category_id = fields.Many2one(
        'asset.accessory.category',
        string='Category',
        tracking=True
    )

    # Identification
    serial_no = fields.Char('Serial Number', tracking=True)
    part_number = fields.Char('Part Number')
    barcode = fields.Char('Barcode/QR Code')

    # Details
    make = fields.Char('Make/Manufacturer')
    model = fields.Char('Model')
    description = fields.Text('Description')

    # Quantity & Status
    quantity = fields.Integer('Quantity', default=1, tracking=True)
    condition = fields.Selection([
        ('new', 'New'),
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('poor', 'Poor'),
        ('damaged', 'Damaged'),
        ('replaced', 'Replaced'),
    ], string='Condition', default='new', tracking=True)

    # Dates
    received_date = fields.Date('Received Date')
    warranty_end_date = fields.Date('Warranty End Date')
    last_inspection_date = fields.Date('Last Inspection Date')
    next_inspection_date = fields.Date('Next Inspection Due')

    # Financial
    purchase_cost = fields.Monetary('Purchase Cost')
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id
    )

    # Replacement tracking
    replaced_date = fields.Date('Replaced Date')
    replacement_reason = fields.Text('Replacement Reason')
    replaced_by_id = fields.Many2one('asset.accessory', string='Replaced By')

    # Status
    active = fields.Boolean('Active', default=True)

    # Related fields from equipment
    equipment_branch_id = fields.Many2one(
        related='equipment_id.branch_id',
        string='Branch',
        store=True
    )
    equipment_department_id = fields.Many2one(
        related='equipment_id.department_id',
        string='Department',
        store=True
    )

    @api.constrains('quantity')
    def _check_quantity(self):
        for record in self:
            if record.quantity < 0:
                raise ValidationError(_('Quantity cannot be negative.'))

    def action_mark_replaced(self):
        """Mark accessory as replaced"""
        self.ensure_one()
        return {
            'name': _('Mark as Replaced'),
            'type': 'ir.actions.act_window',
            'res_model': 'asset.accessory.replace.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_accessory_id': self.id}
        }


class AssetConsumableCategory(models.Model):
    """Category for equipment consumables"""
    _name = 'asset.consumable.category'
    _description = 'Consumable Category'
    _order = 'name'

    name = fields.Char('Category Name', required=True)
    description = fields.Text('Description')
    consumable_type = fields.Selection([
        ('reagent', 'Reagent/Chemical'),
        ('cartridge', 'Cartridge/Kit'),
        ('disposable', 'Disposable Item'),
        ('calibration', 'Calibration Material'),
        ('qc', 'Quality Control Material'),
        ('paper', 'Paper/Print Material'),
        ('filter', 'Filter'),
        ('electrode', 'Electrode'),
        ('other', 'Other'),
    ], string='Type', default='other')
    active = fields.Boolean('Active', default=True)


class AssetConsumable(models.Model):
    """
    Equipment Consumables - Items used/consumed by equipment

    Examples for Blood Gas Analyzer:
    - Test cartridges (single-use per test)
    - Calibration gas cylinders
    - Quality control solutions
    - Thermal paper for printing results

    Examples for Ventilator:
    - Breathing circuits (patient-specific)
    - Bacterial filters
    - HME filters
    - Humidifier chambers
    """
    _name = 'asset.consumable'
    _description = 'Equipment Consumable'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'equipment_id, name'

    name = fields.Char('Consumable Name', required=True, tracking=True)
    equipment_id = fields.Many2one(
        'maintenance.equipment',
        string='Parent Equipment',
        required=True,
        ondelete='cascade',
        tracking=True
    )
    category_id = fields.Many2one(
        'asset.consumable.category',
        string='Category',
        tracking=True
    )

    # Identification
    part_number = fields.Char('Part Number / Catalog Number')
    barcode = fields.Char('Barcode')

    # Details
    make = fields.Char('Manufacturer')
    description = fields.Text('Description')
    unit_of_measure = fields.Char('Unit of Measure', default='Pcs')

    # Usage specification
    tests_per_unit = fields.Integer(
        'Tests/Uses per Unit',
        help='Number of tests or uses per consumable unit. E.g., 100 tests per cartridge'
    )
    shelf_life_days = fields.Integer(
        'Shelf Life (Days)',
        help='Number of days the consumable is valid after opening/receipt'
    )
    storage_conditions = fields.Text(
        'Storage Conditions',
        help='E.g., Store at 2-8°C, Keep away from light'
    )

    # Stock tracking
    minimum_stock = fields.Integer(
        'Minimum Stock Level',
        help='Alert when stock falls below this level',
        tracking=True
    )
    reorder_quantity = fields.Integer(
        'Reorder Quantity',
        help='Suggested quantity to order when reordering'
    )
    current_stock = fields.Integer(
        'Current Stock',
        compute='_compute_current_stock',
        store=True,
        help='Current available stock'
    )
    stock_status = fields.Selection([
        ('adequate', 'Adequate'),
        ('low', 'Low Stock'),
        ('out', 'Out of Stock'),
    ], string='Stock Status', compute='_compute_stock_status', store=True)

    # Financial
    unit_cost = fields.Monetary('Unit Cost')
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id
    )

    # Vendor
    vendor_id = fields.Many2one('res.partner', string='Preferred Vendor')
    vendor_part_number = fields.Char('Vendor Part Number')

    # Status
    active = fields.Boolean('Active', default=True)

    # Usage tracking
    usage_ids = fields.One2many(
        'asset.consumable.usage',
        'consumable_id',
        string='Usage History'
    )
    stock_ids = fields.One2many(
        'asset.consumable.stock',
        'consumable_id',
        string='Stock Entries'
    )

    # Related fields
    equipment_branch_id = fields.Many2one(
        related='equipment_id.branch_id',
        string='Branch',
        store=True
    )
    equipment_department_id = fields.Many2one(
        related='equipment_id.department_id',
        string='Department',
        store=True
    )

    @api.depends('stock_ids.quantity', 'stock_ids.stock_type')
    def _compute_current_stock(self):
        for record in self:
            stock_in = sum(record.stock_ids.filtered(
                lambda s: s.stock_type == 'in'
            ).mapped('quantity'))
            stock_out = sum(record.stock_ids.filtered(
                lambda s: s.stock_type == 'out'
            ).mapped('quantity'))
            record.current_stock = stock_in - stock_out

    @api.depends('current_stock', 'minimum_stock')
    def _compute_stock_status(self):
        for record in self:
            if record.current_stock <= 0:
                record.stock_status = 'out'
            elif record.current_stock <= record.minimum_stock:
                record.stock_status = 'low'
            else:
                record.stock_status = 'adequate'

    def action_add_stock(self):
        """Open wizard to add stock"""
        self.ensure_one()
        return {
            'name': _('Add Stock'),
            'type': 'ir.actions.act_window',
            'res_model': 'asset.consumable.stock.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_consumable_id': self.id,
                'default_stock_type': 'in',
            }
        }

    def action_record_usage(self):
        """Open wizard to record usage/consumption"""
        self.ensure_one()
        return {
            'name': _('Record Usage'),
            'type': 'ir.actions.act_window',
            'res_model': 'asset.consumable.usage',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_consumable_id': self.id,
                'default_equipment_id': self.equipment_id.id,
            }
        }

    @api.model
    def _cron_check_low_stock(self):
        """Cron job to check for low stock and create activities"""
        low_stock_consumables = self.search([
            ('stock_status', 'in', ['low', 'out']),
            ('active', '=', True),
        ])
        for consumable in low_stock_consumables:
            # Create activity for equipment technician
            if consumable.equipment_id.technician_user_id:
                consumable.activity_schedule(
                    'mail.mail_activity_data_todo',
                    user_id=consumable.equipment_id.technician_user_id.id,
                    summary=_('Low Stock Alert: %s') % consumable.name,
                    note=_('Consumable "%s" for equipment "%s" is %s. Current stock: %s, Minimum: %s') % (
                        consumable.name,
                        consumable.equipment_id.name,
                        'out of stock' if consumable.stock_status == 'out' else 'low on stock',
                        consumable.current_stock,
                        consumable.minimum_stock,
                    )
                )


class AssetConsumableStock(models.Model):
    """Track stock movements for consumables"""
    _name = 'asset.consumable.stock'
    _description = 'Consumable Stock Entry'
    _order = 'date desc, id desc'

    consumable_id = fields.Many2one(
        'asset.consumable',
        string='Consumable',
        required=True,
        ondelete='cascade'
    )
    date = fields.Date('Date', required=True, default=fields.Date.today)
    stock_type = fields.Selection([
        ('in', 'Stock In'),
        ('out', 'Stock Out'),
    ], string='Type', required=True)
    quantity = fields.Integer('Quantity', required=True)

    # Stock In details
    batch_number = fields.Char('Batch/Lot Number')
    expiry_date = fields.Date('Expiry Date')
    received_from = fields.Char('Received From')
    purchase_order_ref = fields.Char('PO Reference')

    # Stock Out details
    issued_to = fields.Char('Issued To')
    reason = fields.Selection([
        ('usage', 'Normal Usage'),
        ('expired', 'Expired'),
        ('damaged', 'Damaged'),
        ('return', 'Returned to Vendor'),
        ('other', 'Other'),
    ], string='Reason')

    remarks = fields.Text('Remarks')
    user_id = fields.Many2one(
        'res.users',
        string='Recorded By',
        default=lambda self: self.env.user
    )

    @api.constrains('quantity')
    def _check_quantity(self):
        for record in self:
            if record.quantity <= 0:
                raise ValidationError(_('Quantity must be greater than zero.'))


class AssetConsumableUsage(models.Model):
    """Track usage/consumption of consumables"""
    _name = 'asset.consumable.usage'
    _description = 'Consumable Usage Record'
    _inherit = ['mail.thread']
    _order = 'usage_date desc, id desc'

    consumable_id = fields.Many2one(
        'asset.consumable',
        string='Consumable',
        required=True,
        ondelete='cascade',
        tracking=True
    )
    equipment_id = fields.Many2one(
        'maintenance.equipment',
        string='Equipment',
        required=True,
        tracking=True
    )

    usage_date = fields.Datetime(
        'Usage Date/Time',
        required=True,
        default=fields.Datetime.now
    )
    quantity_used = fields.Integer('Quantity Used', required=True, default=1)

    # Usage context
    maintenance_request_id = fields.Many2one(
        'maintenance.request',
        string='Related Work Order',
        help='If consumable was used during maintenance'
    )
    patient_count = fields.Integer(
        'Patient/Test Count',
        help='Number of patients/tests performed with this consumable'
    )

    # Batch tracking
    batch_number = fields.Char('Batch Number Used')

    # User tracking
    used_by_id = fields.Many2one(
        'res.users',
        string='Used By',
        default=lambda self: self.env.user
    )

    remarks = fields.Text('Remarks')

    # Computed cost
    total_cost = fields.Monetary(
        'Total Cost',
        compute='_compute_total_cost',
        store=True
    )
    currency_id = fields.Many2one(
        related='consumable_id.currency_id',
        string='Currency'
    )

    @api.depends('quantity_used', 'consumable_id.unit_cost')
    def _compute_total_cost(self):
        for record in self:
            record.total_cost = record.quantity_used * (record.consumable_id.unit_cost or 0)

    @api.model
    def create(self, vals):
        """Auto-create stock out entry when usage is recorded"""
        record = super().create(vals)
        # Create corresponding stock out entry
        self.env['asset.consumable.stock'].create({
            'consumable_id': record.consumable_id.id,
            'date': record.usage_date.date() if record.usage_date else fields.Date.today(),
            'stock_type': 'out',
            'quantity': record.quantity_used,
            'reason': 'usage',
            'remarks': _('Auto-created from usage record'),
        })
        return record


class AssetConsumableTemplate(models.Model):
    """
    Templates for equipment-consumable mappings

    This allows defining standard consumables for equipment types.
    E.g., All Blood Gas Analyzers of Model X require these consumables.
    """
    _name = 'asset.consumable.template'
    _description = 'Consumable Template'
    _order = 'name'

    name = fields.Char('Template Name', required=True)
    description = fields.Text('Description')

    # Equipment matching criteria
    equipment_type = fields.Selection([
        ('equipment', 'Medical Equipment'),
        ('tools', 'Tools'),
        ('imd', 'IMD/IMTE'),
        ('building', 'Building'),
        ('it', 'IT'),
    ], string='Equipment Type')
    equipment_make = fields.Char('Equipment Make')
    equipment_model = fields.Char('Equipment Model')
    asset_classification = fields.Selection([
        ('diagnostic', 'Diagnostic Equipment'),
        ('therapeutic', 'Therapeutic Equipment'),
        ('life_support', 'Life Support Equipment'),
        ('monitoring', 'Patient Monitoring'),
        ('laboratory', 'Laboratory Equipment'),
        ('imaging', 'Imaging Equipment'),
        ('surgical', 'Surgical Equipment'),
        ('other', 'Other Medical Equipment'),
    ], string='Asset Classification')

    # Template items
    consumable_line_ids = fields.One2many(
        'asset.consumable.template.line',
        'template_id',
        string='Consumables'
    )
    accessory_line_ids = fields.One2many(
        'asset.accessory.template.line',
        'template_id',
        string='Accessories'
    )

    active = fields.Boolean('Active', default=True)

    def action_apply_to_equipment(self):
        """Open wizard to apply template to selected equipment"""
        self.ensure_one()
        return {
            'name': _('Apply Template to Equipment'),
            'type': 'ir.actions.act_window',
            'res_model': 'asset.consumable.template.apply.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_template_id': self.id}
        }


class AssetConsumableTemplateLine(models.Model):
    """Consumable items in a template"""
    _name = 'asset.consumable.template.line'
    _description = 'Consumable Template Line'
    _order = 'sequence, id'

    sequence = fields.Integer('Sequence', default=10)
    template_id = fields.Many2one(
        'asset.consumable.template',
        string='Template',
        required=True,
        ondelete='cascade'
    )

    name = fields.Char('Consumable Name', required=True)
    category_id = fields.Many2one('asset.consumable.category', string='Category')
    part_number = fields.Char('Part Number')
    make = fields.Char('Manufacturer')
    description = fields.Text('Description')
    unit_of_measure = fields.Char('Unit of Measure', default='Pcs')
    tests_per_unit = fields.Integer('Tests/Uses per Unit')
    shelf_life_days = fields.Integer('Shelf Life (Days)')
    storage_conditions = fields.Text('Storage Conditions')
    minimum_stock = fields.Integer('Minimum Stock Level')
    reorder_quantity = fields.Integer('Reorder Quantity')
    unit_cost = fields.Float('Estimated Unit Cost')
    vendor_id = fields.Many2one('res.partner', string='Preferred Vendor')


class AssetAccessoryTemplateLine(models.Model):
    """Accessory items in a template"""
    _name = 'asset.accessory.template.line'
    _description = 'Accessory Template Line'
    _order = 'sequence, id'

    sequence = fields.Integer('Sequence', default=10)
    template_id = fields.Many2one(
        'asset.consumable.template',
        string='Template',
        required=True,
        ondelete='cascade'
    )

    name = fields.Char('Accessory Name', required=True)
    category_id = fields.Many2one('asset.accessory.category', string='Category')
    part_number = fields.Char('Part Number')
    make = fields.Char('Manufacturer')
    model = fields.Char('Model')
    description = fields.Text('Description')
    quantity = fields.Integer('Standard Quantity', default=1)
