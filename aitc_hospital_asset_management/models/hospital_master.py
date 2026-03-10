# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class HospitalBranch(models.Model):
    """Hospital Branches/Centers"""
    _name = 'hospital.branch'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Hospital Branch'
    _order = 'name'

    name = fields.Char(
        string='Branch Name',
        required=True,
        tracking=True
    )
    code = fields.Char(
        string='Branch Code',
        tracking=True
    )
    address = fields.Text(
        string='Address',
        tracking=True
    )
    phone = fields.Char(
        string='Phone',
        tracking=True
    )
    email = fields.Char(
        string='Email',
        tracking=True
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True
    )

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'Branch code must be unique!'),
    ]

    @api.constrains('email')
    def _check_email(self):
        """Validate email format"""
        for record in self:
            if record.email and '@' not in record.email:
                raise ValidationError(_('Please enter a valid email address.'))


class HospitalBlock(models.Model):
    """Building Blocks within a Branch"""
    _name = 'hospital.block'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Hospital Block'
    _order = 'branch_id, name'

    name = fields.Char(
        string='Block Name',
        required=True,
        tracking=True
    )
    branch_id = fields.Many2one(
        'hospital.branch',
        string='Branch',
        ondelete='restrict',
        tracking=True
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True
    )


class HospitalFloor(models.Model):
    """Floors within a Block"""
    _name = 'hospital.floor'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Hospital Floor'
    _order = 'block_id, sequence, name'

    name = fields.Char(
        string='Floor Name',
        required=True,
        tracking=True
    )
    block_id = fields.Many2one(
        'hospital.block',
        string='Block',
        ondelete='restrict',
        tracking=True
    )
    sequence = fields.Integer(
        string='Sequence',
        default=10,
        tracking=True
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True
    )


class HospitalDepartment(models.Model):
    """Clinical/Admin Departments"""
    _name = 'hospital.department'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Hospital Department'
    _order = 'name'

    name = fields.Char(
        string='Department Name',
        required=True,
        tracking=True
    )
    code = fields.Char(
        string='Department Code',
        tracking=True
    )
    branch_id = fields.Many2one(
        'hospital.branch',
        string='Branch',
        ondelete='restrict',
        tracking=True
    )
    department_type = fields.Selection(
        [
            ('clinical', 'Clinical'),
            ('admin', 'Admin'),
            ('support', 'Support')
        ],
        string='Department Type',
        tracking=True
    )
    hod_id = fields.Many2one(
        'res.users',
        string='Head of Department',
        ondelete='restrict',
        tracking=True
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True
    )

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'Department code must be unique!'),
    ]


class HospitalWard(models.Model):
    """Wards/Units within Departments"""
    _name = 'hospital.ward'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Hospital Ward'
    _order = 'name'

    name = fields.Char(
        string='Ward Name',
        required=True,
        tracking=True
    )
    department_id = fields.Many2one(
        'hospital.department',
        string='Department',
        ondelete='restrict',
        tracking=True
    )
    floor_id = fields.Many2one(
        'hospital.floor',
        string='Floor',
        ondelete='restrict',
        tracking=True
    )
    bed_count = fields.Integer(
        string='Bed Count',
        default=0,
        tracking=True
    )
    incharge_id = fields.Many2one(
        'res.users',
        string='Ward Incharge',
        ondelete='restrict',
        tracking=True
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True
    )

    @api.constrains('bed_count')
    def _check_bed_count(self):
        """Ensure bed count is non-negative"""
        for record in self:
            if record.bed_count < 0:
                raise ValidationError(_('Bed count cannot be negative.'))


# ============================================================================
# MIGRATED MODELS FROM mm_maintenance MODULE
# ============================================================================

class MainPlant(models.Model):
    """Maintenance Plant"""
    _name = 'main.plant'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Maintenance Plant'
    _order = 'name'

    name = fields.Char(
        string='Name',
        required=True,
        tracking=True
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True
    )


class MainDivision(models.Model):
    """Maintenance Division"""
    _name = 'main.division'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Maintenance Division'
    _order = 'name'

    name = fields.Char(
        string='Name',
        required=True,
        tracking=True
    )
    maintenance_type = fields.Selection(
        [
            ('equipment', 'Equipment'),
            ('tool', 'Tool'),
            ('imd', 'IMD'),
            ('building', 'Building'),
            ('it', 'IT')
        ],
        string='Maintenance Type',
        tracking=True
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True
    )


class MainCell(models.Model):
    """Maintenance Cell"""
    _name = 'main.cell'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Maintenance Cell'
    _order = 'name'

    name = fields.Char(
        string='Name',
        required=True,
        tracking=True
    )
    number = fields.Char(
        string='Number',
        tracking=True
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True
    )


class MainLocation(models.Model):
    """Maintenance Location"""
    _name = 'main.location'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Maintenance Location'
    _order = 'name'

    name = fields.Char(
        string='Name',
        required=True,
        tracking=True
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True
    )


class MainShift(models.Model):
    """Maintenance Shift"""
    _name = 'main.shift'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Maintenance Shift'
    _order = 'name'

    name = fields.Char(
        string='Name',
        required=True,
        tracking=True
    )
    start_duration = fields.Float(
        string='Start Time',
        tracking=True,
        help='Start time in hours (e.g., 8.0 for 8:00 AM, 13.5 for 1:30 PM)'
    )
    end_duration = fields.Float(
        string='End Time',
        tracking=True,
        help='End time in hours (e.g., 17.0 for 5:00 PM, 21.5 for 9:30 PM)'
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True
    )

    @api.constrains('start_duration', 'end_duration')
    def _check_duration(self):
        """Validate shift duration"""
        for record in self:
            if record.start_duration and record.end_duration:
                if record.start_duration < 0 or record.start_duration >= 24:
                    raise ValidationError(_('Start time must be between 0 and 24 hours.'))
                if record.end_duration < 0 or record.end_duration >= 24:
                    raise ValidationError(_('End time must be between 0 and 24 hours.'))
                if record.start_duration >= record.end_duration:
                    raise ValidationError(_('End time must be after start time.'))


class MainGroup(models.Model):
    """Maintenance Group"""
    _name = 'main.group'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Maintenance Group'
    _order = 'name'

    name = fields.Char(
        string='Name',
        required=True,
        tracking=True
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True
    )


class MainType(models.Model):
    """Maintenance Type"""
    _name = 'main.type'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Maintenance Type'
    _order = 'name'

    name = fields.Char(
        string='Name',
        required=True,
        tracking=True
    )
    type = fields.Selection(
        [
            ('imte', 'IMTE'),
            ('phenomenon', 'Phenomenon')
        ],
        string='Type',
        tracking=True
    )
    maintenance_type = fields.Selection(
        [
            ('equipment', 'Equipment'),
            ('tool', 'Tool'),
            ('imd', 'IMD'),
            ('building', 'Building'),
            ('it', 'IT')
        ],
        string='Maintenance Type',
        tracking=True
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True
    )


class MainTypeData(models.Model):
    """Maintenance Type Data"""
    _name = 'main.type.data'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Maintenance Type Data'
    _order = 'name'

    name = fields.Char(
        string='Name',
        required=True,
        tracking=True
    )
    type = fields.Selection(
        [
            ('breakdown', 'Breakdown'),
            ('phenomenon', 'Break Down Phenomenon'),
            ('cause', 'Cause Type'),
            ('countermeasure', 'Countermeasure Type')
        ],
        string='Type',
        tracking=True
    )
    maintenance_type = fields.Selection(
        [
            ('equipment', 'Equipment'),
            ('tool', 'Tool'),
            ('imd', 'IMD'),
            ('building', 'Building'),
            ('it', 'IT')
        ],
        string='Maintenance Type',
        tracking=True
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True
    )


class MainDays(models.Model):
    """Maintenance Days"""
    _name = 'main.days'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Maintenance Days'
    _order = 'name'

    name = fields.Char(
        string='Name',
        required=True,
        tracking=True
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True
    )
