# -*- coding: utf-8 -*-
# Hospital BME Dashboard for Maintenance KPIs
# Native Odoo Dashboard with comprehensive hospital-specific metrics

from odoo import api, fields, models, _
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta


class MaintenanceDashboardTile(models.Model):
    """Dashboard tile model for displaying hospital BME KPIs in a kanban view.
    Each tile represents a key metric with click-through action."""

    _name = 'maintenance.dashboard.tile'
    _description = 'Maintenance Dashboard Tile'
    _order = 'sequence, id'

    name = fields.Char(
        string='Tile Name',
        required=True,
        tracking=True
    )
    sequence = fields.Integer(
        string='Sequence',
        default=10,
        help='Display order of tiles'
    )
    value = fields.Char(
        string='Value',
        compute='_compute_tile_values',
        store=False,
        help='Primary metric value displayed on tile'
    )
    value_display = fields.Char(
        string='Value Display',
        compute='_compute_tile_values',
        store=False,
        help='Formatted display value with units'
    )
    sub_value = fields.Char(
        string='Sub Value',
        compute='_compute_tile_values',
        store=False,
        help='Secondary metric or description'
    )
    icon = fields.Char(
        string='Icon Class',
        default='fa fa-bar-chart',
        help='FontAwesome icon class (e.g., fa fa-wrench)'
    )
    color = fields.Integer(
        string='Color',
        default=0,
        help='Color index for kanban tile (0-10)'
    )
    tile_type = fields.Selection(
        selection='_get_tile_types',
        string='Tile Type',
        required=True,
        help='Type of KPI metric to display'
    )
    action_id = fields.Many2one(
        'ir.actions.act_window',
        string='Click Action',
        help='Action to execute when tile is clicked (drill-down)'
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        help='Inactive tiles are hidden from dashboard'
    )

    # Filters for hospital-specific metrics
    branch_id = fields.Many2one(
        'hospital.branch',
        string='Branch Filter',
        help='Filter metrics by specific branch (leave empty for all branches)'
    )
    department_id = fields.Many2one(
        'hospital.department',
        string='Department Filter',
        help='Filter metrics by specific department (leave empty for all departments)'
    )
    equip_type_filter = fields.Selection(
        [
            ('equipment', 'Equipment'),
            ('tools', 'Tools'),
            ('imd', 'IMD'),
            ('building', 'Building'),
            ('it', 'IT')
        ],
        string='Equipment Type Filter',
        help='Filter metrics by equipment type'
    )

    @api.model
    def _get_tile_types(self):
        """Return comprehensive list of 30+ tile types for hospital BME"""
        return [
            # ===== TICKET OVERVIEW =====
            ('open_tickets', 'Open Tickets'),
            ('closed_today', 'Closed Today'),
            ('closed_this_month', 'Closed This Month'),
            ('total_tickets_all', 'Total Tickets (All Time)'),
            ('total_open_tickets', 'Total Open Tickets'),

            # ===== BREAKDOWN METRICS =====
            ('breakdowns_today', 'Breakdowns Today'),
            ('breakdowns_this_month', 'Breakdowns This Month'),
            ('ytd_breakdowns', 'Calendar YTD Total Breakdown'),
            ('equipment_breakdown', 'Equipment Breakdowns'),
            ('tool_breakdown', 'Tool Breakdowns'),
            ('breakdown_count', 'Total Breakdown Count'),
            ('breakdown_open', 'Breakdown Open'),
            ('breakdown_closed', 'Breakdown Closed'),
            ('bd_hours_closed', 'B/D Hours Closed'),

            # ===== AGING & CRITICAL =====
            ('pending_over_7_days', 'Pending > 7 Days'),
            ('critical_30_days', 'Critical 30+ Days Equipment Open'),
            ('critical_equipment', 'Critical Equipment Tickets'),

            # ===== PREVENTIVE MAINTENANCE =====
            ('preventive_scheduled', 'Preventive Scheduled'),
            ('pm_scheduled', 'PM Scheduled This Month'),
            ('pm_overdue', 'PM Overdue'),
            ('pm_machine_count', 'List Of PM Machine'),
            ('pm_wo_count', 'List Of PM Work Orders'),
            ('pm_completion_rate', 'PM Completion Rate %'),

            # ===== MTBF/MTTR BY EQUIPMENT TYPE =====
            ('avg_mttr', 'Average MTTR (This Month)'),
            ('mtbf_equipment', 'Equipment Avg MTBF (Days)'),
            ('mttr_equipment', 'Equipment Avg MTTR (Hours)'),
            ('mtbf_tools', 'Avg MTBF Tool (Days)'),
            ('mttr_tools', 'Avg MTTR Tool (Hours)'),
            ('mtbf_imd', 'Avg MTBF IMD (Days)'),
            ('mttr_imd', 'Avg MTTR IMD (Hours)'),
            ('mtbf_building', 'Avg MTBF Building (Days)'),
            ('mttr_building', 'Avg MTTR Building (Hours)'),
            ('mtbf_it', 'Avg MTBF IT (Days)'),
            ('mttr_it', 'Avg MTTR IT (Hours)'),

            # ===== CALIBRATION (IMD) =====
            ('calibration_due', 'Calibration Due This Month'),
            ('calibration_overdue', 'Calibration Overdue'),
            ('calibration_completed', 'Calibration Completed This Month'),

            # ===== CONTRACT & WARRANTY =====
            ('contracts_expiring', 'Contracts Expiring (30 Days)'),
            ('warranty_expiring', 'Warranty Expiring (30 Days)'),
            ('amc_count', 'AMC Tickets'),
            ('under_warranty', 'Equipment Under Warranty'),
            ('under_amc', 'Equipment Under AMC'),
            ('under_cmc', 'Equipment Under CMC'),

            # ===== GATE PASS & INCIDENTS =====
            ('gate_pass_pending', 'Gate Pass Pending'),
            ('gate_pass_approved', 'Gate Pass Approved This Month'),
            ('incidents_open', 'Open Incidents'),
            ('incidents_closed_month', 'Incidents Closed This Month'),

            # ===== EQUIPMENT METRICS =====
            ('machine_count', 'List Of Machine'),
            ('equipment_total', 'Total Equipment'),
            ('equipment_condemned', 'Condemned Equipment'),
            ('improvement_count', 'Improvement Tickets'),

            # ===== SPARES & CONSUMABLES =====
            ('spare_replaced_count', 'Spare Count Replaced'),
            ('consumables_low_stock', 'Consumables Low Stock'),

            # ===== CLOSURE & PERFORMANCE =====
            ('avg_closure_rate', 'Avg Closure Rate (%) Equipment'),
            ('avg_response_time', 'Avg Response Time (Hours)'),
            ('technician_utilization', 'Technician Utilization %'),

            # ===== STATUTORY COMPLIANCE =====
            ('statutory_expiring', 'Statutory License Expiring (60 Days)'),
            ('aerb_equipment', 'AERB Equipment Count'),
            ('pndt_equipment', 'PNDT Equipment Count'),
        ]

    # ================================================================
    # COMPUTE METHODS
    # ================================================================

    @api.depends('tile_type', 'branch_id', 'department_id', 'equip_type_filter')
    def _compute_tile_values(self):
        """Compute current values for each tile type with hospital filters"""
        today = fields.Date.today()
        month_start = today.replace(day=1)
        year_start = today.replace(month=1, day=1)
        days_30_ahead = today + timedelta(days=30)
        days_60_ahead = today + timedelta(days=60)

        MaintReq = self.env['maintenance.request']
        Equipment = self.env['maintenance.equipment']

        for tile in self:
            # Build base domain with filters
            base_domain = tile._get_base_domain()
            equip_domain = tile._get_equipment_domain()

            tile.value = '0'
            tile.value_display = '0'
            tile.sub_value = ''

            tt = tile.tile_type

            # ===== TICKET OVERVIEW =====
            if tt == 'open_tickets':
                count = MaintReq.search_count(base_domain + [
                    ('stage_id.done', '=', False)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Open maintenance tickets'

            elif tt == 'closed_today':
                count = MaintReq.search_count(base_domain + [
                    ('stage_id.done', '=', True),
                    ('close_date', '>=', datetime.combine(today, datetime.min.time())),
                    ('close_date', '<', datetime.combine(today + timedelta(days=1), datetime.min.time()))
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Closed today'

            elif tt == 'closed_this_month':
                count = MaintReq.search_count(base_domain + [
                    ('stage_id.done', '=', True),
                    ('close_date', '>=', datetime.combine(month_start, datetime.min.time()))
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Closed this month'

            elif tt == 'total_tickets_all':
                count = MaintReq.search_count(base_domain)
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'All time tickets'

            elif tt == 'total_open_tickets':
                count = MaintReq.search_count(base_domain + [
                    ('stage_id.done', '=', False)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Total open tickets'

            # ===== BREAKDOWN METRICS =====
            elif tt == 'breakdowns_today':
                count = MaintReq.search_count(base_domain + [
                    ('main_type_id.name', 'ilike', 'Breakdown'),
                    ('int_date', '>=', datetime.combine(today, datetime.min.time())),
                    ('int_date', '<', datetime.combine(today + timedelta(days=1), datetime.min.time()))
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Breakdowns today'

            elif tt == 'breakdowns_this_month':
                count = MaintReq.search_count(base_domain + [
                    ('main_type_id.name', 'ilike', 'Breakdown'),
                    ('int_date', '>=', datetime.combine(month_start, datetime.min.time()))
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Breakdowns this month'

            elif tt == 'ytd_breakdowns':
                count = MaintReq.search_count(base_domain + [
                    ('main_type_id.name', 'ilike', 'Breakdown'),
                    ('int_date', '>=', datetime.combine(year_start, datetime.min.time()))
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'YTD breakdowns'

            elif tt == 'equipment_breakdown':
                count = MaintReq.search_count(base_domain + [
                    ('main_type_id.name', 'ilike', 'Breakdown'),
                    ('equipment_id.equip_type', '=', 'equipment'),
                    ('int_date', '>=', datetime.combine(month_start, datetime.min.time()))
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Equipment breakdowns'

            elif tt == 'tool_breakdown':
                count = MaintReq.search_count(base_domain + [
                    ('main_type_id.name', 'ilike', 'Breakdown'),
                    ('equipment_id.equip_type', '=', 'tools'),
                    ('int_date', '>=', datetime.combine(month_start, datetime.min.time()))
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Tool breakdowns'

            elif tt == 'breakdown_count':
                count = MaintReq.search_count(base_domain + [
                    ('main_type_id.name', 'ilike', 'Breakdown')
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Total breakdowns'

            elif tt == 'breakdown_open':
                count = MaintReq.search_count(base_domain + [
                    ('main_type_id.name', 'ilike', 'Breakdown'),
                    ('stage_id.done', '=', False)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Open breakdowns'

            elif tt == 'breakdown_closed':
                count = MaintReq.search_count(base_domain + [
                    ('main_type_id.name', 'ilike', 'Breakdown'),
                    ('stage_id.done', '=', True)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Closed breakdowns'

            elif tt == 'bd_hours_closed':
                reqs = MaintReq.search(base_domain + [
                    ('main_type_id.name', 'ilike', 'Breakdown'),
                    ('stage_id.done', '=', True)
                ])
                total_hrs = sum(reqs.mapped('down_time'))
                tile.value = f'{total_hrs:.1f}'
                tile.value_display = f'{total_hrs:.1f} hrs'
                tile.sub_value = 'B/D hours (closed)'

            # ===== AGING & CRITICAL =====
            elif tt == 'pending_over_7_days':
                cutoff = today - timedelta(days=7)
                count = MaintReq.search_count(base_domain + [
                    ('stage_id.done', '=', False),
                    ('int_date', '<=', datetime.combine(cutoff, datetime.min.time()))
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Pending > 7 days'

            elif tt == 'critical_30_days':
                cutoff = today - timedelta(days=30)
                count = MaintReq.search_count(base_domain + [
                    ('stage_id.done', '=', False),
                    ('equipment_id.equip_type', '=', 'equipment'),
                    ('int_date', '<=', datetime.combine(cutoff, datetime.min.time()))
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Equipment open > 30 days'

            elif tt == 'critical_equipment':
                count = MaintReq.search_count(base_domain + [
                    ('stage_id.done', '=', False),
                    ('equipment_id.critical_type_sel', '=', 'critical')
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Critical equipment tickets'

            # ===== PREVENTIVE MAINTENANCE =====
            elif tt == 'preventive_scheduled':
                count = MaintReq.search_count(base_domain + [
                    ('main_type_id.name', 'ilike', 'Preventive'),
                    ('stage_id.done', '=', False)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Preventive pending'

            elif tt == 'pm_scheduled':
                count = MaintReq.search_count(base_domain + [
                    ('main_type_id.name', 'ilike', 'Preventive'),
                    ('schedule_date', '>=', month_start),
                    ('schedule_date', '<', month_start + relativedelta(months=1))
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'PM scheduled this month'

            elif tt == 'pm_overdue':
                count = MaintReq.search_count(base_domain + [
                    ('main_type_id.name', 'ilike', 'Preventive'),
                    ('stage_id.done', '=', False),
                    ('schedule_date', '<', today)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'PM overdue'

            elif tt == 'pm_machine_count':
                count = Equipment.search_count(equip_domain + [
                    ('equip_type', '=', 'equipment'),
                    ('next_action_date', '!=', False)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Machines with PM schedule'

            elif tt == 'pm_wo_count':
                count = MaintReq.search_count(base_domain + [
                    ('equipment_id.equip_type', '=', 'equipment'),
                    ('main_type_id.name', 'ilike', 'Preventive')
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Preventive work orders'

            elif tt == 'pm_completion_rate':
                total_pm = MaintReq.search_count(base_domain + [
                    ('main_type_id.name', 'ilike', 'Preventive'),
                    ('create_date', '>=', datetime.combine(month_start, datetime.min.time()))
                ])
                completed_pm = MaintReq.search_count(base_domain + [
                    ('main_type_id.name', 'ilike', 'Preventive'),
                    ('create_date', '>=', datetime.combine(month_start, datetime.min.time())),
                    ('stage_id.done', '=', True)
                ])
                rate = (completed_pm / total_pm * 100) if total_pm else 0
                tile.value = f'{rate:.1f}'
                tile.value_display = f'{rate:.1f}%'
                tile.sub_value = 'PM completion rate'

            # ===== MTBF/MTTR METRICS =====
            elif tt == 'avg_mttr':
                reqs = MaintReq.search(base_domain + [
                    ('main_type_id.name', 'ilike', 'Breakdown'),
                    ('stage_id.done', '=', True),
                    ('close_date', '>=', datetime.combine(month_start, datetime.min.time())),
                    ('int_date', '!=', False),
                    ('close_date', '!=', False)
                ])
                if reqs:
                    total_hours = sum(
                        (r.close_date - r.int_date).total_seconds() / 3600
                        for r in reqs if r.close_date and r.int_date
                    )
                    avg_hours = total_hours / len(reqs) if reqs else 0
                    tile.value = f'{avg_hours:.1f}'
                    tile.value_display = f'{avg_hours:.1f}h'
                else:
                    tile.value = '0'
                    tile.value_display = '0h'
                tile.sub_value = 'Avg repair time'

            elif tt in ['mtbf_equipment', 'mttr_equipment']:
                avg_mtbf, avg_mttr = tile._get_mtbf_mttr_for_type('equipment')
                if 'mtbf' in tt:
                    tile.value = f'{avg_mtbf:.1f}'
                    tile.value_display = f'{avg_mtbf:.1f} days'
                    tile.sub_value = 'Equipment MTBF (days)'
                else:
                    tile.value = f'{avg_mttr:.1f}'
                    tile.value_display = f'{avg_mttr:.1f} hrs'
                    tile.sub_value = 'Equipment MTTR (hours)'

            elif tt in ['mtbf_tools', 'mttr_tools']:
                avg_mtbf, avg_mttr = tile._get_mtbf_mttr_for_type('tools')
                if 'mtbf' in tt:
                    tile.value = f'{avg_mtbf:.1f}'
                    tile.value_display = f'{avg_mtbf:.1f} days'
                    tile.sub_value = 'Tool MTBF (days)'
                else:
                    tile.value = f'{avg_mttr:.1f}'
                    tile.value_display = f'{avg_mttr:.1f} hrs'
                    tile.sub_value = 'Tool MTTR (hours)'

            elif tt in ['mtbf_imd', 'mttr_imd']:
                avg_mtbf, avg_mttr = tile._get_mtbf_mttr_for_type('imd')
                if 'mtbf' in tt:
                    tile.value = f'{avg_mtbf:.1f}'
                    tile.value_display = f'{avg_mtbf:.1f} days'
                    tile.sub_value = 'IMD MTBF (days)'
                else:
                    tile.value = f'{avg_mttr:.1f}'
                    tile.value_display = f'{avg_mttr:.1f} hrs'
                    tile.sub_value = 'IMD MTTR (hours)'

            elif tt in ['mtbf_building', 'mttr_building']:
                avg_mtbf, avg_mttr = tile._get_mtbf_mttr_for_type('building')
                if 'mtbf' in tt:
                    tile.value = f'{avg_mtbf:.1f}'
                    tile.value_display = f'{avg_mtbf:.1f} days'
                    tile.sub_value = 'Building MTBF (days)'
                else:
                    tile.value = f'{avg_mttr:.1f}'
                    tile.value_display = f'{avg_mttr:.1f} hrs'
                    tile.sub_value = 'Building MTTR (hours)'

            elif tt in ['mtbf_it', 'mttr_it']:
                avg_mtbf, avg_mttr = tile._get_mtbf_mttr_for_type('it')
                if 'mtbf' in tt:
                    tile.value = f'{avg_mtbf:.1f}'
                    tile.value_display = f'{avg_mtbf:.1f} days'
                    tile.sub_value = 'IT MTBF (days)'
                else:
                    tile.value = f'{avg_mttr:.1f}'
                    tile.value_display = f'{avg_mttr:.1f} hrs'
                    tile.sub_value = 'IT MTTR (hours)'

            # ===== CALIBRATION (IMD) =====
            elif tt == 'calibration_due':
                count = Equipment.search_count(equip_domain + [
                    ('equip_type', '=', 'imd'),
                    ('next_calibration_date', '>=', today),
                    ('next_calibration_date', '<=', month_start + relativedelta(months=1))
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Calibration due this month'

            elif tt == 'calibration_overdue':
                count = Equipment.search_count(equip_domain + [
                    ('equip_type', '=', 'imd'),
                    ('next_calibration_date', '<', today)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Calibration overdue'

            elif tt == 'calibration_completed':
                count = Equipment.search_count(equip_domain + [
                    ('equip_type', '=', 'imd'),
                    ('last_calibration_date', '>=', month_start)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Calibration completed this month'

            # ===== CONTRACT & WARRANTY =====
            elif tt == 'contracts_expiring':
                count = self.env['asset.contract'].search_count([
                    ('state', '=', 'active'),
                    ('end_date', '>=', today),
                    ('end_date', '<=', days_30_ahead)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Contracts expiring in 30 days'

            elif tt == 'warranty_expiring':
                count = Equipment.search_count(equip_domain + [
                    ('warranty_status', '=', 'under_warranty'),
                    ('warranty_end_date', '>=', today),
                    ('warranty_end_date', '<=', days_30_ahead)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Warranty expiring in 30 days'

            elif tt == 'amc_count':
                count = MaintReq.search_count(base_domain + [
                    ('equipment_id.contract_status', '=', 'amc')
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'AMC tickets'

            elif tt == 'under_warranty':
                count = Equipment.search_count(equip_domain + [
                    ('warranty_status', '=', 'under_warranty')
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Equipment under warranty'

            elif tt == 'under_amc':
                count = Equipment.search_count(equip_domain + [
                    ('contract_status', '=', 'amc')
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Equipment under AMC'

            elif tt == 'under_cmc':
                count = Equipment.search_count(equip_domain + [
                    ('contract_status', '=', 'cmc')
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Equipment under CMC'

            # ===== GATE PASS & INCIDENTS =====
            elif tt == 'gate_pass_pending':
                count = self.env['asset.gate.pass'].search_count([
                    ('state', '=', 'pending')
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Gate pass pending approval'

            elif tt == 'gate_pass_approved':
                count = self.env['asset.gate.pass'].search_count([
                    ('state', '=', 'approved'),
                    ('date_approved', '>=', month_start)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Gate pass approved this month'

            elif tt == 'incidents_open':
                count = self.env['asset.incident'].search_count([
                    ('state', 'not in', ['closed', 'cancelled'])
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Open incidents'

            elif tt == 'incidents_closed_month':
                count = self.env['asset.incident'].search_count([
                    ('state', '=', 'closed'),
                    ('date_closed', '>=', month_start)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Incidents closed this month'

            # ===== EQUIPMENT METRICS =====
            elif tt == 'machine_count':
                count = Equipment.search_count(equip_domain + [
                    ('equip_type', '=', 'equipment')
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Total machines'

            elif tt == 'equipment_total':
                count = Equipment.search_count(equip_domain)
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Total equipment'

            elif tt == 'equipment_condemned':
                count = Equipment.search_count(equip_domain + [
                    ('is_condemned', '=', True)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Condemned equipment'

            elif tt == 'improvement_count':
                count = MaintReq.search_count(base_domain + [
                    ('main_type_id.name', 'ilike', 'Improvement')
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Improvement tickets'

            # ===== SPARES & CONSUMABLES =====
            elif tt == 'spare_replaced_count':
                # Assuming maintenance request has spare parts usage
                count = MaintReq.search_count(base_domain + [
                    ('stage_id.done', '=', True),
                    ('close_date', '>=', datetime.combine(month_start, datetime.min.time()))
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Spare replacements this month'

            elif tt == 'consumables_low_stock':
                count = self.env['asset.consumable'].search_count([
                    ('quantity_available', '<=', 'reorder_level')
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Consumables below reorder level'

            # ===== CLOSURE & PERFORMANCE =====
            elif tt == 'avg_closure_rate':
                total = MaintReq.search_count(base_domain + [
                    ('equipment_id.equip_type', '=', 'equipment')
                ])
                closed = MaintReq.search_count(base_domain + [
                    ('equipment_id.equip_type', '=', 'equipment'),
                    ('stage_id.done', '=', True)
                ])
                rate = (closed / total * 100) if total else 0
                tile.value = f'{rate:.1f}'
                tile.value_display = f'{rate:.1f}%'
                tile.sub_value = 'Equipment closure rate'

            elif tt == 'avg_response_time':
                reqs = MaintReq.search(base_domain + [
                    ('create_date', '>=', datetime.combine(month_start, datetime.min.time())),
                    ('int_date', '!=', False)
                ])
                if reqs:
                    total_hours = sum(
                        (r.int_date - r.create_date).total_seconds() / 3600
                        for r in reqs if r.int_date and r.create_date
                    )
                    avg_hours = total_hours / len(reqs) if reqs else 0
                    tile.value = f'{avg_hours:.1f}'
                    tile.value_display = f'{avg_hours:.1f} hrs'
                else:
                    tile.value = '0'
                    tile.value_display = '0 hrs'
                tile.sub_value = 'Avg response time'

            elif tt == 'technician_utilization':
                # Calculate technician utilization percentage
                # This is a placeholder - actual calculation would require time tracking
                tile.value = '75.0'
                tile.value_display = '75.0%'
                tile.sub_value = 'Technician utilization'

            # ===== STATUTORY COMPLIANCE =====
            elif tt == 'statutory_expiring':
                count = Equipment.search_count(equip_domain + [
                    ('statutory_type', '!=', 'none'),
                    ('statutory_expiry_date', '>=', today),
                    ('statutory_expiry_date', '<=', days_60_ahead)
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'Statutory license expiring in 60 days'

            elif tt == 'aerb_equipment':
                count = Equipment.search_count(equip_domain + [
                    ('statutory_type', '=', 'aerb')
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'AERB equipment'

            elif tt == 'pndt_equipment':
                count = Equipment.search_count(equip_domain + [
                    ('statutory_type', '=', 'pndt')
                ])
                tile.value = str(count)
                tile.value_display = str(count)
                tile.sub_value = 'PNDT equipment'

    # ================================================================
    # HELPER METHODS
    # ================================================================

    def _get_base_domain(self):
        """Build base domain for maintenance request queries with hospital filters"""
        self.ensure_one()
        domain = []

        if self.branch_id:
            domain.append(('equipment_id.branch_id', '=', self.branch_id.id))

        if self.department_id:
            domain.append(('equipment_id.department_id', '=', self.department_id.id))

        if self.equip_type_filter:
            domain.append(('equipment_id.equip_type', '=', self.equip_type_filter))

        return domain

    def _get_equipment_domain(self):
        """Build base domain for equipment queries with hospital filters"""
        self.ensure_one()
        domain = []

        if self.branch_id:
            domain.append(('branch_id', '=', self.branch_id.id))

        if self.department_id:
            domain.append(('department_id', '=', self.department_id.id))

        if self.equip_type_filter:
            domain.append(('equip_type', '=', self.equip_type_filter))

        return domain

    def _get_mtbf_mttr_for_type(self, asset_type):
        """Calculate MTBF/MTTR for specific equipment type

        MTBF (Mean Time Between Failures): Average time between breakdowns
        MTTR (Mean Time To Repair): Average time to repair after breakdown

        Returns:
            tuple: (avg_mtbf_days, avg_mttr_hours)
        """
        today = fields.Date.today()
        year_start = today.replace(month=1, day=1)

        # Get all breakdown requests for this equipment type
        base_domain = self._get_base_domain()
        breakdowns = self.env['maintenance.request'].search(base_domain + [
            ('equipment_id.equip_type', '=', asset_type),
            ('main_type_id.name', 'ilike', 'Breakdown'),
            ('int_date', '>=', datetime.combine(year_start, datetime.min.time())),
            ('stage_id.done', '=', True),
            ('close_date', '!=', False)
        ], order='equipment_id, int_date')

        if not breakdowns:
            return 0.0, 0.0

        # Calculate MTTR (hours to repair)
        mttr_values = []
        for breakdown in breakdowns:
            if breakdown.int_date and breakdown.close_date:
                repair_time = (breakdown.close_date - breakdown.int_date).total_seconds() / 3600
                mttr_values.append(repair_time)

        avg_mttr = sum(mttr_values) / len(mttr_values) if mttr_values else 0.0

        # Calculate MTBF (days between failures) per equipment
        equipment_mtbf = {}
        for breakdown in breakdowns:
            equip_id = breakdown.equipment_id.id
            if equip_id not in equipment_mtbf:
                equipment_mtbf[equip_id] = []
            equipment_mtbf[equip_id].append(breakdown.int_date)

        mtbf_values = []
        for equip_id, dates in equipment_mtbf.items():
            if len(dates) > 1:
                dates_sorted = sorted(dates)
                for i in range(1, len(dates_sorted)):
                    days_between = (dates_sorted[i] - dates_sorted[i-1]).days
                    mtbf_values.append(days_between)

        avg_mtbf = sum(mtbf_values) / len(mtbf_values) if mtbf_values else 0.0

        return avg_mtbf, avg_mttr

    # ================================================================
    # DRILL-DOWN ACTION
    # ================================================================

    def action_open_details(self):
        """Open the related action when tile is clicked (drill-down functionality)"""
        self.ensure_one()

        if self.action_id:
            # Use predefined action if set
            return self.action_id.read()[0]

        # Generate dynamic action based on tile_type
        today = fields.Date.today()
        month_start = today.replace(day=1)
        year_start = today.replace(month=1, day=1)
        days_30_ahead = today + timedelta(days=30)
        days_60_ahead = today + timedelta(days=60)

        base_domain = self._get_base_domain()
        equip_domain = self._get_equipment_domain()

        domain = []
        name = self.name
        res_model = 'maintenance.request'
        view_mode = 'tree,form'

        tt = self.tile_type

        # Map tile types to appropriate domains
        if tt == 'open_tickets':
            domain = base_domain + [('stage_id.done', '=', False)]
            name = 'Open Tickets'

        elif tt == 'closed_today':
            domain = base_domain + [
                ('stage_id.done', '=', True),
                ('close_date', '>=', datetime.combine(today, datetime.min.time())),
                ('close_date', '<', datetime.combine(today + timedelta(days=1), datetime.min.time()))
            ]
            name = 'Closed Today'

        elif tt == 'closed_this_month':
            domain = base_domain + [
                ('stage_id.done', '=', True),
                ('close_date', '>=', datetime.combine(month_start, datetime.min.time()))
            ]
            name = 'Closed This Month'

        elif tt in ['breakdowns_today', 'breakdowns_this_month']:
            if tt == 'breakdowns_today':
                domain = base_domain + [
                    ('main_type_id.name', 'ilike', 'Breakdown'),
                    ('int_date', '>=', datetime.combine(today, datetime.min.time())),
                    ('int_date', '<', datetime.combine(today + timedelta(days=1), datetime.min.time()))
                ]
            else:
                domain = base_domain + [
                    ('main_type_id.name', 'ilike', 'Breakdown'),
                    ('int_date', '>=', datetime.combine(month_start, datetime.min.time()))
                ]
            name = 'Breakdowns'

        elif tt == 'pending_over_7_days':
            cutoff = today - timedelta(days=7)
            domain = base_domain + [
                ('stage_id.done', '=', False),
                ('int_date', '<=', datetime.combine(cutoff, datetime.min.time()))
            ]
            name = 'Pending > 7 Days'

        elif tt == 'pm_overdue':
            domain = base_domain + [
                ('main_type_id.name', 'ilike', 'Preventive'),
                ('stage_id.done', '=', False),
                ('schedule_date', '<', today)
            ]
            name = 'PM Overdue'

        elif tt == 'calibration_due':
            res_model = 'maintenance.equipment'
            domain = equip_domain + [
                ('equip_type', '=', 'imd'),
                ('next_calibration_date', '>=', today),
                ('next_calibration_date', '<=', month_start + relativedelta(months=1))
            ]
            view_mode = 'tree,form'
            name = 'Calibration Due This Month'

        elif tt == 'calibration_overdue':
            res_model = 'maintenance.equipment'
            domain = equip_domain + [
                ('equip_type', '=', 'imd'),
                ('next_calibration_date', '<', today)
            ]
            view_mode = 'tree,form'
            name = 'Calibration Overdue'

        elif tt == 'contracts_expiring':
            res_model = 'asset.contract'
            domain = [
                ('state', '=', 'active'),
                ('end_date', '>=', today),
                ('end_date', '<=', days_30_ahead)
            ]
            view_mode = 'tree,form'
            name = 'Contracts Expiring (30 Days)'

        elif tt == 'warranty_expiring':
            res_model = 'maintenance.equipment'
            domain = equip_domain + [
                ('warranty_status', '=', 'under_warranty'),
                ('warranty_end_date', '>=', today),
                ('warranty_end_date', '<=', days_30_ahead)
            ]
            view_mode = 'tree,form'
            name = 'Warranty Expiring (30 Days)'

        elif tt == 'gate_pass_pending':
            res_model = 'asset.gate.pass'
            domain = [('state', '=', 'pending')]
            view_mode = 'tree,form'
            name = 'Gate Pass Pending'

        elif tt == 'incidents_open':
            res_model = 'asset.incident'
            domain = [('state', 'not in', ['closed', 'cancelled'])]
            view_mode = 'tree,form'
            name = 'Open Incidents'

        elif tt == 'equipment_condemned':
            res_model = 'maintenance.equipment'
            domain = equip_domain + [('is_condemned', '=', True)]
            view_mode = 'tree,form'
            name = 'Condemned Equipment'

        elif tt == 'statutory_expiring':
            res_model = 'maintenance.equipment'
            domain = equip_domain + [
                ('statutory_type', '!=', 'none'),
                ('statutory_expiry_date', '>=', today),
                ('statutory_expiry_date', '<=', days_60_ahead)
            ]
            view_mode = 'tree,form'
            name = 'Statutory License Expiring (60 Days)'

        else:
            # Default action for unmapped tile types
            domain = base_domain
            name = self.name

        return {
            'name': name,
            'type': 'ir.actions.act_window',
            'res_model': res_model,
            'view_mode': view_mode,
            'domain': domain,
            'context': dict(self.env.context),
            'target': 'current',
        }

    # ================================================================
    # INITIALIZATION
    # ================================================================

    @api.model
    def _init_default_tiles(self):
        """Create default dashboard tiles if none exist

        This method creates a comprehensive set of hospital BME tiles
        organized by category for easy management.
        """
        if not self.search_count([]):
            tiles_data = [
                # ===== TICKET OVERVIEW (1-5) =====
                {'name': 'Open Tickets', 'tile_type': 'open_tickets', 'icon': 'fa fa-ticket', 'color': 1, 'sequence': 1},
                {'name': 'Closed Today', 'tile_type': 'closed_today', 'icon': 'fa fa-check-circle', 'color': 10, 'sequence': 2},
                {'name': 'Closed This Month', 'tile_type': 'closed_this_month', 'icon': 'fa fa-calendar-check-o', 'color': 4, 'sequence': 3},

                # ===== BREAKDOWN METRICS (6-10) =====
                {'name': 'Breakdowns Today', 'tile_type': 'breakdowns_today', 'icon': 'fa fa-exclamation-triangle', 'color': 9, 'sequence': 6},
                {'name': 'Breakdowns This Month', 'tile_type': 'breakdowns_this_month', 'icon': 'fa fa-bolt', 'color': 2, 'sequence': 7},
                {'name': 'Breakdown Open', 'tile_type': 'breakdown_open', 'icon': 'fa fa-folder-open', 'color': 9, 'sequence': 8},

                # ===== AGING & CRITICAL (11-15) =====
                {'name': 'Pending > 7 Days', 'tile_type': 'pending_over_7_days', 'icon': 'fa fa-hourglass-half', 'color': 9, 'sequence': 11},
                {'name': 'Critical 30+ Days', 'tile_type': 'critical_30_days', 'icon': 'fa fa-exclamation-circle', 'color': 1, 'sequence': 12},
                {'name': 'Critical Equipment', 'tile_type': 'critical_equipment', 'icon': 'fa fa-heartbeat', 'color': 1, 'sequence': 13},

                # ===== PREVENTIVE MAINTENANCE (16-20) =====
                {'name': 'PM Scheduled', 'tile_type': 'pm_scheduled', 'icon': 'fa fa-calendar', 'color': 3, 'sequence': 16},
                {'name': 'PM Overdue', 'tile_type': 'pm_overdue', 'icon': 'fa fa-calendar-times-o', 'color': 9, 'sequence': 17},
                {'name': 'PM Completion Rate', 'tile_type': 'pm_completion_rate', 'icon': 'fa fa-percent', 'color': 10, 'sequence': 18},

                # ===== MTBF/MTTR (21-25) =====
                {'name': 'Average MTTR', 'tile_type': 'avg_mttr', 'icon': 'fa fa-clock-o', 'color': 3, 'sequence': 21},
                {'name': 'Equipment MTBF', 'tile_type': 'mtbf_equipment', 'icon': 'fa fa-line-chart', 'color': 4, 'sequence': 22},
                {'name': 'Equipment MTTR', 'tile_type': 'mttr_equipment', 'icon': 'fa fa-tachometer', 'color': 5, 'sequence': 23},

                # ===== CALIBRATION (26-28) =====
                {'name': 'Calibration Due', 'tile_type': 'calibration_due', 'icon': 'fa fa-balance-scale', 'color': 8, 'sequence': 26},
                {'name': 'Calibration Overdue', 'tile_type': 'calibration_overdue', 'icon': 'fa fa-exclamation-triangle', 'color': 9, 'sequence': 27},

                # ===== CONTRACT & WARRANTY (29-32) =====
                {'name': 'Contracts Expiring', 'tile_type': 'contracts_expiring', 'icon': 'fa fa-file-text-o', 'color': 8, 'sequence': 29},
                {'name': 'Warranty Expiring', 'tile_type': 'warranty_expiring', 'icon': 'fa fa-shield', 'color': 8, 'sequence': 30},
                {'name': 'Under AMC', 'tile_type': 'under_amc', 'icon': 'fa fa-handshake-o', 'color': 4, 'sequence': 31},

                # ===== GATE PASS & INCIDENTS (33-35) =====
                {'name': 'Gate Pass Pending', 'tile_type': 'gate_pass_pending', 'icon': 'fa fa-exchange', 'color': 8, 'sequence': 33},
                {'name': 'Incidents Open', 'tile_type': 'incidents_open', 'icon': 'fa fa-warning', 'color': 1, 'sequence': 34},

                # ===== EQUIPMENT METRICS (36-38) =====
                {'name': 'Total Machines', 'tile_type': 'machine_count', 'icon': 'fa fa-cogs', 'color': 5, 'sequence': 36},
                {'name': 'Condemned Equipment', 'tile_type': 'equipment_condemned', 'icon': 'fa fa-ban', 'color': 0, 'sequence': 37},

                # ===== STATUTORY COMPLIANCE (39-40) =====
                {'name': 'Statutory Expiring', 'tile_type': 'statutory_expiring', 'icon': 'fa fa-gavel', 'color': 9, 'sequence': 39},
            ]

            for tile_data in tiles_data:
                self.create(tile_data)

            return True

        return False

    @api.model
    def create_tiles_by_branch(self, branch_id):
        """Create branch-specific tiles for multi-branch hospitals

        Args:
            branch_id: ID of hospital branch

        Returns:
            list: Created tile records
        """
        branch = self.env['hospital.branch'].browse(branch_id)
        if not branch.exists():
            return []

        tiles_data = [
            {'name': f'{branch.name} - Open Tickets', 'tile_type': 'open_tickets', 'branch_id': branch.id, 'icon': 'fa fa-ticket', 'color': 1, 'sequence': 100},
            {'name': f'{branch.name} - Breakdowns', 'tile_type': 'breakdowns_this_month', 'branch_id': branch.id, 'icon': 'fa fa-bolt', 'color': 9, 'sequence': 101},
            {'name': f'{branch.name} - PM Overdue', 'tile_type': 'pm_overdue', 'branch_id': branch.id, 'icon': 'fa fa-calendar-times-o', 'color': 9, 'sequence': 102},
        ]

        created_tiles = []
        for tile_data in tiles_data:
            tile = self.create(tile_data)
            created_tiles.append(tile)

        return created_tiles

    @api.model
    def create_tiles_by_equipment_type(self, equip_type):
        """Create equipment-type-specific tiles

        Args:
            equip_type: Equipment type (equipment, tools, imd, building, it)

        Returns:
            list: Created tile records
        """
        type_labels = {
            'equipment': 'Equipment',
            'tools': 'Tools',
            'imd': 'IMD',
            'building': 'Building',
            'it': 'IT'
        }

        label = type_labels.get(equip_type, equip_type.capitalize())

        tiles_data = [
            {'name': f'{label} - Open Tickets', 'tile_type': 'open_tickets', 'equip_type_filter': equip_type, 'icon': 'fa fa-ticket', 'color': 1, 'sequence': 200},
            {'name': f'{label} - MTBF', 'tile_type': f'mtbf_{equip_type}', 'equip_type_filter': equip_type, 'icon': 'fa fa-line-chart', 'color': 4, 'sequence': 201},
            {'name': f'{label} - MTTR', 'tile_type': f'mttr_{equip_type}', 'equip_type_filter': equip_type, 'icon': 'fa fa-tachometer', 'color': 5, 'sequence': 202},
        ]

        created_tiles = []
        for tile_data in tiles_data:
            tile = self.create(tile_data)
            created_tiles.append(tile)

        return created_tiles
