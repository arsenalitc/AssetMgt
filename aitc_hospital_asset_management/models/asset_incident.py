# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import datetime


class AssetIncident(models.Model):
    """Asset Incident/Adverse Event Reporting for Hospital Equipment"""
    _name = 'asset.incident'
    _description = 'Asset Incident Report'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'incident_date desc, id desc'
    _rec_name = 'name'

    # ========================================
    # 1. BASIC INFO
    # ========================================
    name = fields.Char(
        string='Incident Reference',
        required=True,
        readonly=True,
        default='New',
        copy=False,
        tracking=True,
        help='Auto-generated sequence number for incident report'
    )

    equipment_id = fields.Many2one(
        comodel_name='maintenance.equipment',
        string='Equipment',
        required=True,
        ondelete='restrict',
        tracking=True,
        index=True,
        help='Equipment involved in the incident'
    )

    request_id = fields.Many2one(
        comodel_name='maintenance.request',
        string='Related Work Order',
        ondelete='set null',
        tracking=True,
        help='Reference to work order if incident occurred during maintenance'
    )

    # ========================================
    # 2. INCIDENT DETAILS
    # ========================================
    incident_date = fields.Datetime(
        string='Incident Date & Time',
        required=True,
        default=fields.Datetime.now,
        tracking=True,
        help='Date and time when the incident occurred'
    )

    incident_type = fields.Selection(
        selection=[
            ('malfunction', 'Equipment Malfunction'),
            ('safety', 'Safety Hazard'),
            ('quality', 'Quality Issue'),
            ('patient_harm', 'Patient Harm'),
            ('near_miss', 'Near Miss'),
            ('other', 'Other'),
        ],
        string='Incident Type',
        required=True,
        tracking=True,
        help='Type/Category of the incident'
    )

    severity = fields.Selection(
        selection=[
            ('minor', 'Minor - No significant impact'),
            ('moderate', 'Moderate - Some impact, managed'),
            ('major', 'Major - Significant impact'),
            ('critical', 'Critical - Severe impact/Emergency'),
        ],
        string='Severity',
        required=True,
        tracking=True,
        help='Severity level of the incident'
    )

    description = fields.Text(
        string='Incident Description',
        required=True,
        tracking=True,
        help='Detailed description of what happened'
    )

    immediate_action = fields.Text(
        string='Immediate Action Taken',
        tracking=True,
        help='Actions taken immediately after the incident'
    )

    # ========================================
    # 3. LOCATION
    # ========================================
    branch_id = fields.Many2one(
        comodel_name='hospital.branch',
        string='Branch',
        tracking=True,
        help='Hospital branch where incident occurred'
    )

    department_id = fields.Many2one(
        comodel_name='hospital.department',
        string='Department',
        tracking=True,
        help='Department where incident occurred'
    )

    ward_id = fields.Many2one(
        comodel_name='hospital.ward',
        string='Ward',
        tracking=True,
        domain="[('department_id', '=', department_id)]",
        help='Ward where incident occurred'
    )

    # ========================================
    # 4. PATIENT IMPACT
    # ========================================
    patient_affected = fields.Boolean(
        string='Patient Affected',
        default=False,
        tracking=True,
        help='Indicates if any patient was affected by this incident'
    )

    patient_count = fields.Integer(
        string='Number of Patients Affected',
        default=0,
        tracking=True,
        help='Total number of patients affected'
    )

    patient_details = fields.Text(
        string='Patient Details (Anonymized)',
        tracking=True,
        help='Anonymized details about affected patients (no PHI)'
    )

    injury_type = fields.Selection(
        selection=[
            ('none', 'No Injury'),
            ('minor', 'Minor Injury'),
            ('moderate', 'Moderate Injury'),
            ('severe', 'Severe Injury'),
            ('death', 'Death'),
        ],
        string='Injury Type',
        default='none',
        tracking=True,
        help='Type of injury if patient was harmed'
    )

    # ========================================
    # 5. REPORTER
    # ========================================
    reported_by_id = fields.Many2one(
        comodel_name='res.users',
        string='Reported By',
        default=lambda self: self.env.user,
        required=True,
        tracking=True,
        help='Person who reported the incident'
    )

    reported_date = fields.Datetime(
        string='Report Date',
        default=fields.Datetime.now,
        required=True,
        readonly=True,
        help='Date and time when incident was reported'
    )

    reporter_department_id = fields.Many2one(
        comodel_name='hospital.department',
        string='Reporter Department',
        tracking=True,
        help='Department of the person reporting'
    )

    # ========================================
    # 6. QUALITY DEPARTMENT
    # ========================================
    quality_user_id = fields.Many2one(
        comodel_name='res.users',
        string='Quality Representative',
        tracking=True,
        help='Quality department representative assigned to this incident'
    )

    quality_acknowledged = fields.Boolean(
        string='Quality Acknowledged',
        default=False,
        tracking=True,
        help='Indicates if Quality department has acknowledged the incident'
    )

    quality_ack_date = fields.Datetime(
        string='Quality Acknowledgement Date',
        readonly=True,
        tracking=True,
        help='Date and time when Quality department acknowledged'
    )

    quality_remarks = fields.Text(
        string='Quality Remarks',
        tracking=True,
        help='Remarks from Quality department'
    )

    quality_classification = fields.Selection(
        selection=[
            ('equipment_failure', 'Equipment Failure'),
            ('user_error', 'User Error'),
            ('process_failure', 'Process Failure'),
            ('design_flaw', 'Design Flaw'),
            ('other', 'Other'),
        ],
        string='Quality Classification',
        tracking=True,
        help='Quality department classification of root cause'
    )

    # ========================================
    # 7. INVESTIGATION
    # ========================================
    investigation_required = fields.Boolean(
        string='Investigation Required',
        default=False,
        tracking=True,
        help='Indicates if formal investigation is required'
    )

    investigator_id = fields.Many2one(
        comodel_name='res.users',
        string='Investigator',
        tracking=True,
        help='Person assigned to investigate the incident'
    )

    investigation_start_date = fields.Date(
        string='Investigation Start Date',
        tracking=True,
        help='Date when investigation started'
    )

    investigation_end_date = fields.Date(
        string='Investigation End Date',
        tracking=True,
        help='Date when investigation was completed'
    )

    root_cause = fields.Text(
        string='Root Cause Analysis',
        tracking=True,
        help='Identified root cause of the incident'
    )

    contributing_factors = fields.Text(
        string='Contributing Factors',
        tracking=True,
        help='Factors that contributed to the incident'
    )

    # ========================================
    # 8. CORRECTIVE ACTIONS
    # ========================================
    corrective_action = fields.Text(
        string='Corrective Action',
        tracking=True,
        help='Actions taken to correct the immediate problem'
    )

    preventive_action = fields.Text(
        string='Preventive Action',
        tracking=True,
        help='Actions taken to prevent recurrence'
    )

    action_taken_by_id = fields.Many2one(
        comodel_name='res.users',
        string='Action Taken By',
        tracking=True,
        help='Person responsible for implementing actions'
    )

    action_date = fields.Date(
        string='Action Date',
        tracking=True,
        help='Date when corrective/preventive actions were completed'
    )

    # ========================================
    # 9. RESOLUTION
    # ========================================
    resolution_summary = fields.Text(
        string='Resolution Summary',
        tracking=True,
        help='Summary of how the incident was resolved'
    )

    resolved_by_id = fields.Many2one(
        comodel_name='res.users',
        string='Resolved By',
        tracking=True,
        help='Person who resolved the incident'
    )

    resolved_date = fields.Datetime(
        string='Resolution Date',
        tracking=True,
        help='Date and time when incident was resolved'
    )

    # ========================================
    # 10. STATE
    # ========================================
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('reported', 'Reported'),
            ('acknowledged', 'Acknowledged by Quality'),
            ('investigating', 'Under Investigation'),
            ('resolved', 'Resolved'),
            ('closed', 'Closed'),
        ],
        string='Status',
        default='draft',
        required=True,
        tracking=True,
        help='Current status of the incident report'
    )

    # ========================================
    # ADDITIONAL FIELDS
    # ========================================
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True,
        help='Company owning this incident report'
    )

    notes = fields.Text(
        string='Additional Notes',
        help='Any additional notes or information'
    )

    active = fields.Boolean(
        string='Active',
        default=True,
        help='Set to False to archive the record'
    )

    # Computed fields for reporting
    days_to_acknowledge = fields.Integer(
        string='Days to Acknowledge',
        compute='_compute_response_times',
        store=True,
        help='Number of days from report to acknowledgement'
    )

    days_to_resolve = fields.Integer(
        string='Days to Resolve',
        compute='_compute_response_times',
        store=True,
        help='Number of days from report to resolution'
    )

    # ========================================
    # COMPUTED FIELDS
    # ========================================
    @api.depends('reported_date', 'quality_ack_date', 'resolved_date')
    def _compute_response_times(self):
        """Compute response and resolution times"""
        for record in self:
            if record.reported_date and record.quality_ack_date:
                delta = record.quality_ack_date - record.reported_date
                record.days_to_acknowledge = delta.days
            else:
                record.days_to_acknowledge = 0

            if record.reported_date and record.resolved_date:
                delta = record.resolved_date - record.reported_date
                record.days_to_resolve = delta.days
            else:
                record.days_to_resolve = 0

    # ========================================
    # CONSTRAINTS
    # ========================================
    @api.constrains('incident_date', 'reported_date')
    def _check_dates(self):
        """Validate that report date is not before incident date"""
        for record in self:
            if record.incident_date and record.reported_date:
                if record.reported_date < record.incident_date:
                    raise ValidationError(_('Report date cannot be before incident date.'))

    @api.constrains('investigation_start_date', 'investigation_end_date')
    def _check_investigation_dates(self):
        """Validate investigation dates"""
        for record in self:
            if record.investigation_start_date and record.investigation_end_date:
                if record.investigation_end_date < record.investigation_start_date:
                    raise ValidationError(_('Investigation end date cannot be before start date.'))

    @api.constrains('patient_affected', 'patient_count')
    def _check_patient_impact(self):
        """Validate patient impact fields"""
        for record in self:
            if record.patient_affected and record.patient_count < 1:
                raise ValidationError(_('If patient is affected, patient count must be at least 1.'))
            if not record.patient_affected and record.patient_count > 0:
                raise ValidationError(_('Patient count should be 0 if no patient is affected.'))

    @api.constrains('patient_count')
    def _check_patient_count(self):
        """Validate patient count is non-negative"""
        for record in self:
            if record.patient_count < 0:
                raise ValidationError(_('Patient count cannot be negative.'))

    # ========================================
    # ORM METHODS
    # ========================================
    @api.model_create_multi
    def create(self, vals_list):
        """Override create to auto-generate sequence"""
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('asset.incident') or 'New'
        return super(AssetIncident, self).create(vals_list)

    def write(self, vals):
        """Override write to handle state changes"""
        result = super(AssetIncident, self).write(vals)

        # Auto-set investigation required for critical incidents
        for record in self:
            if record.severity == 'critical' and not record.investigation_required:
                record.investigation_required = True

        return result

    def unlink(self):
        """Prevent deletion of non-draft incidents"""
        for record in self:
            if record.state not in ['draft']:
                raise UserError(_('You cannot delete an incident that has been reported. Archive it instead.'))
        return super(AssetIncident, self).unlink()

    # ========================================
    # ACTION METHODS
    # ========================================
    def action_report(self):
        """Submit incident report"""
        for record in self:
            if record.state != 'draft':
                raise UserError(_('Only draft incidents can be reported.'))

            if not record.equipment_id:
                raise UserError(_('Please select an equipment before reporting.'))
            if not record.description:
                raise UserError(_('Please provide incident description before reporting.'))

            # Auto-set investigation required for critical/major incidents
            investigation_required = record.severity in ['critical', 'major']

            record.write({
                'state': 'reported',
                'reported_date': fields.Datetime.now(),
                'investigation_required': investigation_required or record.investigation_required,
            })

            # Send notification to Quality department
            if record.quality_user_id:
                record._send_notification(
                    user=record.quality_user_id,
                    subject=_('New Incident Report - Action Required'),
                    message=_(
                        'Incident %s for equipment %s has been reported. Severity: %s. Please review and acknowledge.'
                    ) % (record.name, record.equipment_id.name, dict(record._fields['severity'].selection).get(record.severity))
                )

            # Post message in chatter
            record.message_post(
                body=_('Incident reported. Severity: %s. Type: %s.') % (
                    dict(record._fields['severity'].selection).get(record.severity),
                    dict(record._fields['incident_type'].selection).get(record.incident_type)
                ),
                subject=_('Incident Reported')
            )

            # Create activity for Quality department
            if record.quality_user_id:
                record.activity_schedule(
                    activity_type_id=self.env.ref('mail.mail_activity_data_todo').id,
                    user_id=record.quality_user_id.id,
                    summary=_('Acknowledge Incident Report'),
                    note=_(
                        'Please review and acknowledge incident report %s for equipment %s.'
                    ) % (record.name, record.equipment_id.name)
                )

    def action_quality_acknowledge(self):
        """Quality department acknowledges the incident"""
        for record in self:
            if record.state != 'reported':
                raise UserError(_('Only reported incidents can be acknowledged by Quality.'))

            # Determine next state
            next_state = 'investigating' if record.investigation_required else 'acknowledged'

            record.write({
                'state': next_state,
                'quality_acknowledged': True,
                'quality_ack_date': fields.Datetime.now(),
                'quality_user_id': self.env.user.id if not record.quality_user_id else record.quality_user_id.id,
            })

            # Post message in chatter
            record.message_post(
                body=_('Acknowledged by Quality department: %s. Remarks: %s') % (
                    self.env.user.name,
                    record.quality_remarks or 'None'
                ),
                subject=_('Quality Acknowledgement')
            )

            # If investigation required, notify investigator
            if record.investigation_required and record.investigator_id:
                record._send_notification(
                    user=record.investigator_id,
                    subject=_('Incident Investigation Required'),
                    message=_(
                        'Incident %s requires investigation. Please start investigation process.'
                    ) % record.name
                )

                # Create activity for investigator
                record.activity_schedule(
                    activity_type_id=self.env.ref('mail.mail_activity_data_todo').id,
                    user_id=record.investigator_id.id,
                    summary=_('Investigate Incident'),
                    note=_(
                        'Please investigate incident %s for equipment %s.'
                    ) % (record.name, record.equipment_id.name)
                )

    def action_start_investigation(self):
        """Start formal investigation"""
        for record in self:
            if record.state not in ['reported', 'acknowledged']:
                raise UserError(_('Only reported or acknowledged incidents can start investigation.'))

            if not record.investigation_required:
                raise UserError(_('Investigation is not marked as required for this incident.'))

            record.write({
                'state': 'investigating',
                'investigation_start_date': fields.Date.context_today(self),
                'investigator_id': self.env.user.id if not record.investigator_id else record.investigator_id.id,
            })

            # Post message in chatter
            record.message_post(
                body=_('Investigation started by %s.') % self.env.user.name,
                subject=_('Investigation Started')
            )

    def action_resolve(self):
        """Mark incident as resolved"""
        for record in self:
            if record.state not in ['acknowledged', 'investigating']:
                raise UserError(_('Only acknowledged or investigating incidents can be resolved.'))

            if not record.resolution_summary:
                raise UserError(_('Please provide a resolution summary before resolving.'))

            record.write({
                'state': 'resolved',
                'resolved_by_id': self.env.user.id,
                'resolved_date': fields.Datetime.now(),
            })

            # Post message in chatter
            record.message_post(
                body=_('Incident resolved by %s. Summary: %s') % (
                    self.env.user.name,
                    record.resolution_summary
                ),
                subject=_('Incident Resolved')
            )

            # Notify stakeholders
            stakeholders = [record.reported_by_id, record.quality_user_id, record.investigator_id]
            for user in stakeholders:
                if user and user != self.env.user:
                    record._send_notification(
                        user=user,
                        subject=_('Incident Resolved'),
                        message=_(
                            'Incident %s has been resolved. Resolution: %s'
                        ) % (record.name, record.resolution_summary[:100])
                    )

    def action_close(self):
        """Close the incident"""
        for record in self:
            if record.state != 'resolved':
                raise UserError(_('Only resolved incidents can be closed.'))

            record.write({
                'state': 'closed',
            })

            # Post message in chatter
            record.message_post(
                body=_('Incident closed by %s.') % self.env.user.name,
                subject=_('Incident Closed')
            )

            # Mark all activities as done
            record.activity_ids.action_feedback(feedback='Incident closed')

    def action_reopen(self):
        """Reopen a closed incident"""
        for record in self:
            if record.state != 'closed':
                raise UserError(_('Only closed incidents can be reopened.'))

            record.write({
                'state': 'resolved',
            })

            # Post message in chatter
            record.message_post(
                body=_('Incident reopened by %s.') % self.env.user.name,
                subject=_('Incident Reopened')
            )

    def action_reset_to_draft(self):
        """Reset incident to draft state"""
        for record in self:
            if record.state == 'closed':
                raise UserError(_('Cannot reset a closed incident to draft. Reopen it first.'))

            record.write({
                'state': 'draft',
                'quality_acknowledged': False,
                'quality_ack_date': False,
            })

            # Post message in chatter
            record.message_post(
                body=_('Incident reset to draft by %s.') % self.env.user.name,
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
        try:
            self.activity_schedule(
                activity_type_id=self.env.ref('mail.mail_activity_data_todo').id,
                user_id=user.id,
                summary=subject,
                note=message,
            )
        except Exception:
            # If activity creation fails, still send message
            pass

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

    @api.onchange('patient_affected')
    def _onchange_patient_affected(self):
        """Reset patient fields if not affected"""
        if not self.patient_affected:
            self.patient_count = 0
            self.patient_details = False
            self.injury_type = 'none'

    @api.onchange('severity')
    def _onchange_severity(self):
        """Auto-set investigation required for critical/major incidents"""
        if self.severity in ['critical', 'major']:
            self.investigation_required = True

    @api.onchange('equipment_id')
    def _onchange_equipment_id(self):
        """Auto-populate location from equipment"""
        if self.equipment_id:
            self.branch_id = self.equipment_id.branch_id
            self.department_id = self.equipment_id.department_id
