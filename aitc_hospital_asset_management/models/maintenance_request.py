# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import logging
from datetime import datetime, date, timedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


class MaintenanceRequest(models.Model):
    """
    Hospital BME Maintenance Request
    Extends base maintenance.request with hospital-specific functionality
    """
    _inherit = 'maintenance.request'

    # ========================================
    # 1. MAINTENANCE TYPE
    # ========================================
    maintenance_type = fields.Selection(
        selection_add=[
            ('equipment', 'Equipment'),
            ('tool', 'Tool'),
            ('imd', 'IMD'),
            ('building', 'Building'),
            ('it', 'IT'),
        ],
        string='Maintenance Type',
        default="equipment",
        ondelete={
            'equipment': 'set default',
            'tool': 'set default',
            'imd': 'set default',
            'building': 'set default',
            'it': 'set default',
        })

    # ========================================
    # 2. HOSPITAL LOCATION HIERARCHY
    # ========================================
    branch_id = fields.Many2one(
        'hospital.branch',
        string='Branch',
        tracking=True,
        index=True
    )
    department_id = fields.Many2one(
        'hospital.department',
        string='Department',
        tracking=True,
        index=True
    )
    ward_id = fields.Many2one(
        'hospital.ward',
        string='Ward',
        tracking=True,
        index=True
    )
    location_id = fields.Many2one(
        'main.location',
        string='Location',
        tracking=True
    )

    # ========================================
    # 3. WORK ORDER DETAILS
    # ========================================
    defect = fields.Char(
        string='Nature of Defect',
        required=True,
        tracking=True
    )
    subject = fields.Char(
        string='Subject',
        tracking=True
    )
    break_down = fields.Datetime(
        string='Breakdown Date & Time',
        tracking=True
    )
    break_reason = fields.Char(
        string='Breakdown Reason',
        tracking=True
    )
    action_taken = fields.Char(
        string='Action Taken',
        tracking=True
    )

    # ========================================
    # 4. ASSIGNMENT
    # ========================================
    user_id = fields.Many2one(
        'res.users',
        string='BME Engineer',
        tracking=True,
        index=True
    )
    attend_user_id = fields.Many2one(
        'res.users',
        string='Attended By',
        tracking=True
    )
    manager_user_id = fields.Many2one(
        'res.users',
        string='BME Manager',
        tracking=True
    )

    # ========================================
    # 5. ACKNOWLEDGEMENT
    # ========================================
    acknowledge = fields.Boolean(
        string='Acknowledged',
        default=False,
        tracking=True
    )
    act_by = fields.Many2one(
        'res.users',
        string='Acknowledged By',
        readonly=True,
        tracking=True
    )
    act_date = fields.Datetime(
        string='Acknowledged Date',
        readonly=True,
        tracking=True
    )
    act_remarks = fields.Char(
        string='Acknowledgement Remarks',
        tracking=True
    )

    # ========================================
    # 6. TIMING
    # ========================================
    int_date = fields.Date(
        string='Target Date',
        required=True,
        tracking=True
    )
    target_date = fields.Date(
        string='Target Date (Alternative)',
        tracking=True
    )
    completed_time = fields.Datetime(
        string='Completed Date & Time',
        readonly=True,
        tracking=True
    )
    down_time = fields.Float(
        string='Total Down Time',
        help='Downtime in hours (decimal)',
        tracking=True
    )

    # ========================================
    # 7. CLASSIFICATION
    # ========================================
    main_type_id = fields.Many2one(
        'main.type',
        string='Type of Maintenance',
        tracking=True
    )
    shift_id = fields.Many2one(
        'main.shift',
        string='Shift',
        tracking=True
    )
    breakdown_id = fields.Many2one(
        'main.type.data',
        string='Type of Breakdown',
        domain=[('type', '=', 'breakdown')],
        tracking=True
    )
    phenomenon_id = fields.Many2one(
        'main.type.data',
        string='Break Down Phenomenon',
        domain=[('type', '=', 'phenomenon')],
        tracking=True
    )
    cause_id = fields.Many2one(
        'main.type.data',
        string='Cause Type',
        domain=[('type', '=', 'cause')],
        tracking=True
    )
    countermeasure_id = fields.Many2one(
        'main.type.data',
        string='Countermeasure Type',
        domain=[('type', '=', 'countermeasure')],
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
    severity = fields.Selection(
        [
            ('0', 'Very Low'),
            ('1', 'Low'),
            ('2', 'Normal'),
            ('3', 'High')
        ],
        string='Severity',
        tracking=True
    )

    # ========================================
    # 8. SPARES
    # ========================================
    spare_replaced = fields.Boolean(
        string='Spare Replaced',
        default=False,
        tracking=True
    )
    spare_replace_line = fields.One2many(
        'spare.replacement.line',
        'request_id',
        string='Spare Replacement Lines'
    )

    # ========================================
    # 9. CONTRACT LINK
    # ========================================
    contract_id = fields.Many2one(
        'asset.contract',
        string='Contract',
        tracking=True,
        help='Related AMC/CMC contract'
    )

    # ========================================
    # 10. PM FLAG
    # ========================================
    pm_main = fields.Boolean(
        string='Preventive Maintenance',
        default=False,
        tracking=True
    )

    # ========================================
    # 11. USER VERIFICATION
    # ========================================
    user_act_date = fields.Datetime(
        string='User Verified Time',
        readonly=True,
        tracking=True
    )
    closing_status = fields.Selection(
        [
            ('closed', 'Closed'),
            ('closed_deviation', 'Closed with Deviation'),
            ('dispute', 'Dispute')
        ],
        string='Closing Status',
        tracking=True
    )

    # ========================================
    # 12. ADDITIONAL FIELDS
    # ========================================
    # From legacy system
    owner_user_email = fields.Char(
        string='Reporter Email',
        related='owner_user_id.login',
        store=True
    )
    user_email = fields.Char(
        string='Engineer Email',
        related='user_id.login',
        store=True
    )
    machine_name = fields.Char(
        string='Machine Name'
    )
    archive = fields.Boolean(
        string='Archived',
        default=False
    )
    cancel_reason = fields.Char(
        string='Cancel Reason',
        readonly=True
    )

    # Additional migrated fields for compatibility
    plant_id = fields.Many2one(
        'main.plant',
        string='Plant',
        tracking=True
    )
    division_id = fields.Many2one(
        'main.division',
        string='Division',
        tracking=True
    )
    cell_id = fields.Many2one(
        'main.cell',
        string='Cell No',
        tracking=True
    )

    # Attachments
    document = fields.Binary(
        string='Attachment'
    )
    document_name = fields.Char(
        string='File Name'
    )
    tech_doc = fields.Binary(
        string='Technical Attachment'
    )
    tech_doc_name = fields.Char(
        string='Technical File Name'
    )

    # ========================================
    # COMPUTED FIELDS
    # ========================================
    can_edit_technician_tab = fields.Boolean(
        compute='_compute_can_edit_technician_tab',
        string='Can Edit Technician Tab'
    )

    @api.depends('maintenance_type')
    def _compute_can_edit_technician_tab(self):
        """Check if current user has engineer or manager role for this maintenance type"""
        for record in self:
            can_edit = False
            groups = self.ENGINEER_MANAGER_GROUPS.get(record.maintenance_type, [])
            for group in groups:
                try:
                    if self.env.user.has_group(group):
                        can_edit = True
                        break
                except ValueError:
                    continue
            record.can_edit_technician_tab = can_edit

    # ========================================
    # GROUP MAPPINGS
    # ========================================
    # Mapping of maintenance types to their technician groups
    TECHNICIAN_GROUP_MAPPING = {
        'equipment': 'aitc_hospital_asset_management.group_bme_equipment_engineer',
        'tool': 'aitc_hospital_asset_management.group_bme_tool_engineer',
        'imd': 'aitc_hospital_asset_management.group_bme_imd_engineer',
        'building': 'aitc_hospital_asset_management.group_bme_building_engineer',
        'it': 'aitc_hospital_asset_management.group_bme_it_technician',
    }

    # Mapping of maintenance types to their manager groups
    MANAGER_GROUP_MAPPING = {
        'equipment': 'aitc_hospital_asset_management.group_bme_equipment_manager',
        'tool': 'aitc_hospital_asset_management.group_bme_tool_manager',
        'imd': 'aitc_hospital_asset_management.group_bme_imd_manager',
        'building': 'aitc_hospital_asset_management.group_bme_building_manager',
        'it': 'aitc_hospital_asset_management.group_bme_it_manager',
    }

    # Mapping of maintenance types to their engineer/manager groups (for tab editing)
    ENGINEER_MANAGER_GROUPS = {
        'equipment': [
            'aitc_hospital_asset_management.group_bme_equipment_engineer',
            'aitc_hospital_asset_management.group_bme_equipment_manager'
        ],
        'tool': [
            'aitc_hospital_asset_management.group_bme_tool_engineer',
            'aitc_hospital_asset_management.group_bme_tool_manager'
        ],
        'imd': [
            'aitc_hospital_asset_management.group_bme_imd_engineer',
            'aitc_hospital_asset_management.group_bme_imd_manager'
        ],
        'building': [
            'aitc_hospital_asset_management.group_bme_building_engineer',
            'aitc_hospital_asset_management.group_bme_building_manager'
        ],
        'it': [
            'aitc_hospital_asset_management.group_bme_it_technician',
            'aitc_hospital_asset_management.group_bme_it_manager'
        ],
    }

    # ========================================
    # MESSAGE TRACKING
    # ========================================
    def _track_subtype(self, init_values):
        """Only send tracking notifications when stage changes to Open or Closed.
        Suppresses the base maintenance module's automatic email on every stage change."""
        self.ensure_one()
        if 'stage_id' in init_values:
            if self.stage_id.name == 'Open':
                # Send email notification to engineer
                return self.env.ref(
                    'aitc_hospital_asset_management.mt_request_stage_open',
                    raise_if_not_found=False
                ) or self.env['mail.message.subtype']
            elif self.stage_id.name == 'Closed':
                # Send email notification on closure
                return self.env.ref(
                    'aitc_hospital_asset_management.mt_request_stage_closed',
                    raise_if_not_found=False
                ) or self.env['mail.message.subtype']
            # Return empty subtype for all other stage changes — no email sent
            return self.env['mail.message.subtype']
        return super()._track_subtype(init_values)

    # ========================================
    # CRUD METHODS
    # ========================================
    @api.model_create_multi
    def create(self, vals_list):
        """Override create to set sequence based on maintenance type"""
        for vals in vals_list:
            # Set sequence based on maintenance type
            if vals.get('maintenance_type') == 'equipment':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'maintenance.request.equipment'
                ) or 'New'
            elif vals.get('maintenance_type') == 'tool':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'maintenance.request.tool'
                ) or 'New'
            elif vals.get('maintenance_type') == 'imd':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'maintenance.request.imd'
                ) or 'New'
            elif vals.get('maintenance_type') == 'it':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'maintenance.request.it'
                ) or 'New'
            elif vals.get('maintenance_type') == 'building':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'maintenance.request.building'
                ) or 'New'
            else:
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'maintenance.request'
                ) or 'New'

            # Handle PM schedule updates
            if vals.get('defect') == 'Preventive Maintenance':
                if vals.get('equipment_id'):
                    current_date = fields.Datetime.now().date()
                    equipment = self.env['maintenance.equipment'].browse(vals['equipment_id'])
                    if equipment.period:
                        next_date = current_date + timedelta(days=equipment.period)
                        equipment.write({'next_action_date': next_date})

                        _logger.info(
                            "PM Schedule - Create Date: %s, Period: %s days, Next PM Date: %s",
                            current_date, equipment.period, next_date
                        )

            # Validate required target date
            if not vals.get('int_date'):
                raise UserError(_('Target Date is required.'))

        return super().create(vals_list)

    def write(self, vals):
        """Override write - validates int_date field"""
        if not vals.get('int_date') and 'int_date' in vals:
            raise UserError(_('Target Date is required.'))
        return super().write(vals)

    # ========================================
    # CONSTRAINTS
    # ========================================
    @api.constrains('user_id', 'maintenance_type')
    def _check_technician_group(self):
        """Validate that the selected technician belongs to the correct group for the maintenance type"""
        for record in self:
            if not record.user_id or not record.maintenance_type:
                continue

            group_xmlid = self.TECHNICIAN_GROUP_MAPPING.get(record.maintenance_type)
            if not group_xmlid:
                continue

            try:
                group = self.env.ref(group_xmlid, raise_if_not_found=False)
                if group and record.user_id.id not in group.users.ids:
                    type_labels = {
                        'equipment': 'Equipment Engineer',
                        'tool': 'Tool Engineer',
                        'imd': 'IMD Engineer',
                        'building': 'Building Engineer',
                        'it': 'IT Technician',
                    }
                    type_label = type_labels.get(record.maintenance_type, record.maintenance_type)
                    raise ValidationError(
                        _('The selected technician "%s" is not a valid %s. '
                          'Please select a user from the correct technician group.')
                        % (record.user_id.name, type_label)
                    )
            except ValueError:
                # Group doesn't exist, skip validation
                continue

    @api.constrains('manager_user_id', 'maintenance_type')
    def _check_manager_group(self):
        """Validate that the selected manager belongs to the correct group for the maintenance type"""
        for record in self:
            if not record.manager_user_id or not record.maintenance_type:
                continue
            group_xmlid = self.MANAGER_GROUP_MAPPING.get(record.maintenance_type)
            if not group_xmlid:
                continue
            try:
                group = self.env.ref(group_xmlid, raise_if_not_found=False)
                if group and record.manager_user_id.id not in group.users.ids:
                    type_labels = {
                        'equipment': 'Equipment Manager',
                        'tool': 'Tool Manager',
                        'imd': 'IMD Manager',
                        'building': 'Building Manager',
                        'it': 'IT Manager',
                    }
                    type_label = type_labels.get(record.maintenance_type, record.maintenance_type)
                    raise ValidationError(
                        _('The selected manager "%s" is not a valid %s. '
                          'Please select a user from the correct manager group.')
                        % (record.manager_user_id.name, type_label)
                    )
            except ValueError:
                continue

    # ========================================
    # ONCHANGE METHODS
    # ========================================
    @api.onchange('maintenance_type')
    def _onchange_maintenance_type(self):
        """Filter user_id and manager_user_id dropdowns based on maintenance type"""
        if not self.maintenance_type:
            return
        domain = {}
        tech_group_xmlid = self.TECHNICIAN_GROUP_MAPPING.get(self.maintenance_type)
        mgr_group_xmlid = self.MANAGER_GROUP_MAPPING.get(self.maintenance_type)
        if tech_group_xmlid:
            try:
                tech_group = self.env.ref(tech_group_xmlid, raise_if_not_found=False)
                if tech_group:
                    domain['user_id'] = [('id', 'in', tech_group.users.ids)]
            except ValueError:
                pass
        if mgr_group_xmlid:
            try:
                mgr_group = self.env.ref(mgr_group_xmlid, raise_if_not_found=False)
                if mgr_group:
                    domain['manager_user_id'] = [('id', 'in', mgr_group.users.ids)]
            except ValueError:
                pass
        if domain:
            return {'domain': domain}

    @api.onchange('equipment_id')
    def _onchange_equipment_id(self):
        """Auto-populate fields from equipment"""
        if self.equipment_id:
            # Get equipment fields
            equipment = self.equipment_id

            # Set machine name
            self.machine_name = equipment.location if hasattr(equipment, 'location') else equipment.name

            # Set maintenance type based on equipment type
            if hasattr(equipment, 'equip_type'):
                equip_type_map = {
                    'equipment': 'equipment',
                    'tools': 'tool',
                    'imd': 'imd',
                    'building': 'building',
                    'it': 'it',
                }
                mapped_type = equip_type_map.get(equipment.equip_type)
                if mapped_type:
                    self.maintenance_type = mapped_type

            # Set location fields if available
            if hasattr(equipment, 'cell_id'):
                self.cell_id = equipment.cell_id
            if hasattr(equipment, 'division_id'):
                self.division_id = equipment.division_id
            if hasattr(equipment, 'plant_id'):
                self.plant_id = equipment.plant_id
            if hasattr(equipment, 'critical_type_sel'):
                self.critical_type_sel = equipment.critical_type_sel

            # Reset user assignments
            self.user_id = False
            self.manager_user_id = False

    @api.onchange('break_down')
    def _onchange_break_down(self):
        """Calculate downtime and shift"""
        self.down_time = self._compute_down_time_hours(self.break_down, self.completed_time)
        self.shift_id = self._get_shift()

    @api.onchange('completed_time')
    def _onchange_completed_time(self):
        """Calculate downtime and set manager"""
        self.down_time = self._compute_down_time_hours(self.break_down, self.completed_time)
        if not self.manager_user_id:
            self.manager_user_id = self.env.user.id

    @api.onchange('down_time')
    def _onchange_down_time(self):
        """Ensure down_time is recalculated from timestamps"""
        if self.down_time:
            if self.completed_time and self.break_down:
                self.down_time = self._compute_down_time_hours(self.break_down, self.completed_time)
            else:
                self.down_time = 0.0

    @api.onchange('stage_id')
    def _onchange_stage_id(self):
        """Handle stage changes"""
        # Prevent manual stage changes (except for first stage)
        if self.stage_id.id != 1 and self._origin.id:
            if self.maintenance_type != 'building' and not self.pm_main:
                raise UserError(_('You are not allowed to change stage manually. Please use Next/Previous Stage buttons.'))

        # Handle specific stage transitions
        if self.stage_id.name == 'User Verified':
            self.user_act_date = fields.Datetime.now()

        if self.stage_id.name == 'Work Completed':
            self.completed_time = fields.Datetime.now()

        if self.stage_id.name == 'Closed':
            # Validate manager role
            managers = self._get_managers()
            if self.env.user.id not in managers:
                raise UserError(_('Only managers can close this stage.'))

    # ========================================
    # BUSINESS METHODS
    # ========================================
    def acknowledged_by(self):
        """Acknowledge the maintenance request"""
        self.ensure_one()
        if not self.act_remarks:
            raise UserError(_('Acknowledgement Remarks are required.'))

        self.write({
            'act_by': self.env.user.id,
            'act_date': fields.Datetime.now(),
            'acknowledge': True
        })

        if not self.user_id:
            self.write({'user_id': self.env.user.id})

    def next_stage_des(self):
        """Move to next stage with validations"""
        self.ensure_one()

        # Get all stages in order
        stages = self.env['maintenance.stage'].search([], order='sequence asc')
        stage_ids = stages.ids

        current_index = stage_ids.index(self.stage_id.id)

        # Check if at last stage
        if current_index >= len(stage_ids) - 1:
            return

        next_stage = stages.browse(stage_ids[current_index + 1])

        # Validate target date
        if not self.int_date:
            raise UserError(_('Target Date is required.'))

        # Get user groups
        manager_users = self._get_managers()
        technician_users = self._get_technicians()
        user_users = self._get_users()

        # Stage-specific validations
        if next_stage.name == 'Open':
            # Users can move to Open
            if self.env.user.id not in user_users + manager_users:
                raise UserError(_('You are not eligible to move to this stage.'))

        elif next_stage.name == 'In Progress':
            # Technicians need to acknowledge first
            if self.env.user.id not in technician_users + manager_users:
                raise UserError(_('You are not eligible to move to this stage.'))
            if not self.acknowledge:
                raise UserError(_('Acknowledgement is required before moving to In Progress.'))

        elif next_stage.name in ['Waiting for Spares', 'Work Completed']:
            # Technicians and managers
            if self.env.user.id not in technician_users + manager_users:
                raise UserError(_('You are not eligible to move to this stage.'))

        elif next_stage.name == 'User Verified':
            # Users and managers
            if self.env.user.id not in user_users + manager_users:
                raise UserError(_('You are not eligible to move to this stage.'))

        elif next_stage.name == 'Closed':
            # Only managers
            if self.env.user.id not in manager_users:
                raise UserError(_('Only managers can close maintenance requests.'))

            # Check for incomplete activities
            self._check_scheduled_activities()

        # Update stage
        vals = {'stage_id': next_stage.id}

        # Stage-specific field updates
        if next_stage.name == 'User Verified':
            vals['user_act_date'] = fields.Datetime.now()

        if next_stage.name == 'Work Completed':
            completed_time = fields.Datetime.now()
            vals['completed_time'] = completed_time
            vals['down_time'] = self._compute_down_time_hours(self.break_down, completed_time)
            if self.env.user.id in manager_users:
                vals['manager_user_id'] = self.env.user.id

        if next_stage.name == 'Closed':
            vals['close_date'] = fields.Datetime.now()

        self.write(vals)

        # Send email notifications for Open and Closed stages
        if next_stage.name in ('Open', 'Closed'):
            self._send_stage_notification()

    def prev_stage_des(self):
        """Move to previous stage with validations"""
        self.ensure_one()

        # Get all stages in order
        stages = self.env['maintenance.stage'].search([], order='sequence asc')
        stage_ids = stages.ids

        current_index = stage_ids.index(self.stage_id.id)

        # Check if at first stage
        if current_index <= 0:
            return

        prev_stage = stages.browse(stage_ids[current_index - 1])

        # Get user groups
        manager_users = self._get_managers()
        technician_users = self._get_technicians()
        user_users = self._get_users()

        # Stage-specific validations
        if prev_stage.name in ['Open', 'In Progress', 'Waiting for Spares']:
            # Technicians and managers
            if self.env.user.id not in technician_users + manager_users:
                raise UserError(_('You are not eligible to move to this stage.'))

        elif prev_stage.name == 'Work Completed':
            # Users and managers
            if self.env.user.id not in user_users + manager_users:
                raise UserError(_('You are not eligible to move to this stage.'))

        elif prev_stage.name in ['User Verified', 'Closed']:
            # Only managers
            if self.env.user.id not in manager_users:
                raise UserError(_('You are not eligible to move to this stage.'))

        # Update stage
        vals = {'stage_id': prev_stage.id}

        # Clear stage-specific fields
        if prev_stage.name == 'User Verified':
            vals['user_act_date'] = False

        if prev_stage.name == 'Work Completed':
            vals['completed_time'] = False
            vals['down_time'] = 0.0

        if prev_stage.name == 'Closed':
            vals['close_date'] = False

        self.write(vals)

        # Send email notification when moving back to Open
        if prev_stage.name == 'Open':
            self._send_stage_notification()

    # ========================================
    # HELPER METHODS
    # ========================================
    def _get_managers(self):
        """Get manager user IDs for current maintenance type"""
        managers = []

        group_mapping = self.MANAGER_GROUP_MAPPING
        maintenance_type = self.env.context.get('maintenance_type') or self.maintenance_type

        if maintenance_type:
            group_xmlid = group_mapping.get(maintenance_type)
            if group_xmlid:
                try:
                    group = self.env.ref(group_xmlid, raise_if_not_found=False)
                    if group:
                        managers = group.users.ids
                except ValueError:
                    pass

        return managers

    def _get_technicians(self):
        """Get technician user IDs for current maintenance type"""
        technicians = []

        group_mapping = self.TECHNICIAN_GROUP_MAPPING
        maintenance_type = self.env.context.get('maintenance_type') or self.maintenance_type

        if maintenance_type:
            group_xmlid = group_mapping.get(maintenance_type)
            if group_xmlid:
                try:
                    group = self.env.ref(group_xmlid, raise_if_not_found=False)
                    if group:
                        technicians = group.users.ids
                except ValueError:
                    pass

        return technicians

    def _get_users(self):
        """Get basic user IDs for current maintenance type (reporters)"""
        users = []

        # Basic user groups (for reporters/requesters)
        basic_group_mapping = {
            'equipment': 'aitc_hospital_asset_management.group_bme_equipment_user',
            'tool': 'aitc_hospital_asset_management.group_bme_tool_user',
            'imd': 'aitc_hospital_asset_management.group_bme_imd_user',
            'building': 'aitc_hospital_asset_management.group_bme_building_user',
            'it': 'aitc_hospital_asset_management.group_bme_it_user'
        }

        maintenance_type = self.env.context.get('maintenance_type') or self.maintenance_type

        if maintenance_type:
            group_xmlid = basic_group_mapping.get(maintenance_type)
            if group_xmlid:
                try:
                    group = self.env.ref(group_xmlid, raise_if_not_found=False)
                    if group:
                        users = group.users.ids
                except ValueError:
                    pass

            # Also include technicians in user permissions
            technicians = self._get_technicians()
            users = list(set(users + technicians))

        return users

    def _compute_down_time_hours(self, dt_start, dt_end):
        """Compute downtime as decimal hours for float_time widget (e.g. 1.5 = 01:30)."""
        if dt_start and dt_end:
            diff = dt_end - dt_start
            total_seconds = diff.days * 86400 + diff.seconds
            return total_seconds / 3600.0
        return 0.0

    def _get_shift(self):
        """Calculate shift based on breakdown time"""
        if self.break_down:
            for shift in self.env['main.shift'].search([]):
                # Convert breakdown time to float hours
                time_data = str(self.break_down).split(' ')[0].split('-')
                time_data1 = str(self.break_down).split(' ')[1].split(':')
                time_change = timedelta(hours=5, minutes=30)  # Timezone adjustment
                date_and_time = datetime(
                    int(time_data[0]), int(time_data[1]), int(time_data[2]),
                    int(time_data1[0]), int(time_data1[1]), int(time_data1[2])
                )
                date_and_time = date_and_time + time_change
                time_hour = str(date_and_time).split(' ')[1]
                time_hour = time_hour.split(':')[0] + '.' + time_hour.split(':')[1]

                if shift.start_duration <= float(time_hour) <= shift.end_duration:
                    return shift.id
        return False

    def _check_scheduled_activities(self):
        """Check for incomplete activities before closing ticket"""
        self.ensure_one()
        activities = self.env['mail.activity'].search([
            ('res_id', '=', self.id),
            ('res_model', '=', 'maintenance.request'),
            ('activity_type_id', '!=', False),
            ('state', '=', 'planned'),
        ])

        if activities:
            raise UserError(
                _('There are incomplete activities. Please complete all activities before closing the ticket.')
            )

    def _send_stage_notification(self):
        """Send email notification to followers"""
        self.ensure_one()
        follower_partner_ids = self.message_partner_ids.ids

        template = self.env.ref(
            'aitc_hospital_asset_management.email_template_stage_request',
            raise_if_not_found=False
        )

        if template:
            for partner_id in follower_partner_ids:
                if partner_id != self.env.user.partner_id.id:
                    template.send_mail(
                        self.id,
                        force_send=True,
                        email_values={'recipient_ids': [(6, 0, [partner_id])]}
                    )

    # ========================================
    # CRON METHODS
    # ========================================
    @api.model
    def _update_pm(self):
        """
        Scheduled action to create preventive maintenance requests
        Runs daily to check for equipment requiring PM based on next_action_date
        """
        # Look ahead 8 days for PM scheduling
        today = date.today() + timedelta(days=8)

        equipments = self.env['maintenance.equipment'].search([
            ('next_action_date', '=', today)
        ])

        for equipment in equipments:
            maintenance_type = ''
            sequence = ''

            # Determine maintenance type and sequence
            if hasattr(equipment, 'equip_type'):
                equip_type = equipment.equip_type

                if equip_type == 'equipment':
                    maintenance_type = 'equipment'
                    sequence = self.env['ir.sequence'].next_by_code('maintenance.request.equipment')
                elif equip_type == 'tools':
                    maintenance_type = 'tool'
                    sequence = self.env['ir.sequence'].next_by_code('maintenance.request.tool')
                elif equip_type == 'imd':
                    maintenance_type = 'imd'
                    sequence = self.env['ir.sequence'].next_by_code('maintenance.request.imd')
                elif equip_type == 'building':
                    maintenance_type = 'building'
                    sequence = self.env['ir.sequence'].next_by_code('maintenance.request.building')
                elif equip_type == 'it':
                    maintenance_type = 'it'
                    sequence = self.env['ir.sequence'].next_by_code('maintenance.request.it')

            if not sequence:
                sequence = self.env['ir.sequence'].next_by_code('maintenance.request') or 'New'

            # Get default stage (first stage in sequence)
            default_stage = self.env['maintenance.stage'].search(
                [], order='sequence asc', limit=1
            )

            # Prepare values for PM request
            vals = {
                'name': sequence,
                'maintenance_type': maintenance_type or 'equipment',
                'equipment_id': equipment.id,
                'machine_name': equipment.location if hasattr(equipment, 'location') else equipment.name,
                'owner_user_id': equipment.technician_user_id.id if hasattr(equipment, 'technician_user_id') and equipment.technician_user_id else self.env.user.id,
                'break_down': datetime.now(),
                'int_date': today,
                'user_id': equipment.technician_user_id.id if hasattr(equipment, 'technician_user_id') and equipment.technician_user_id else False,
                'company_id': equipment.company_id.id if equipment.company_id else self.env.company.id,
                'maintenance_team_id': equipment.maintenance_team_id.id if hasattr(equipment, 'maintenance_team_id') and equipment.maintenance_team_id else False,
                'defect': 'Preventive Maintenance',
                'stage_id': default_stage.id if default_stage else False,
                'pm_main': True
            }

            # Add location fields if available
            if hasattr(equipment, 'cell_id') and equipment.cell_id:
                vals['cell_id'] = equipment.cell_id.id
            if hasattr(equipment, 'division_id') and equipment.division_id:
                vals['division_id'] = equipment.division_id.id
            if hasattr(equipment, 'plant_id') and equipment.plant_id:
                vals['plant_id'] = equipment.plant_id.id

            # Create PM request
            self.create(vals)

            _logger.info(
                "PM Request Created - Equipment: %s, Type: %s, Date: %s",
                equipment.name, maintenance_type, today
            )


class SpareReplacementLine(models.Model):
    """Spare Parts Replacement Line"""
    _name = 'spare.replacement.line'
    _description = 'Spare Replacement Line'
    _order = 'id'

    request_id = fields.Many2one(
        'maintenance.request',
        string='Maintenance Request',
        required=True,
        ondelete='cascade',
        index=True
    )
    name = fields.Char(
        string='Spare Name',
        required=True
    )
    quantity = fields.Float(
        string='Quantity',
        default=1.0
    )
    description = fields.Text(
        string='Description'
    )

    @api.constrains('quantity')
    def _check_quantity(self):
        """Ensure quantity is positive"""
        for record in self:
            if record.quantity <= 0:
                raise ValidationError(_('Quantity must be greater than zero.'))
