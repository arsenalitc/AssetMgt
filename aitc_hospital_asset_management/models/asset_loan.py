# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date


class AssetLoan(models.Model):
    """Asset Loan - Internal Equipment Transfers"""
    _name = 'asset.loan'
    _description = 'Asset Loan - Internal Equipment Transfers'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'request_date desc, id desc'
    _rec_name = 'name'

    # ========================================
    # 1. BASIC INFO
    # ========================================
    name = fields.Char(
        string='Loan Reference',
        required=True,
        readonly=True,
        default='New',
        copy=False,
        tracking=True,
        help='Auto-generated sequence number for loan transaction'
    )

    equipment_id = fields.Many2one(
        comodel_name='maintenance.equipment',
        string='Equipment/Standby Unit',
        required=True,
        ondelete='restrict',
        tracking=True,
        index=True,
        help='Equipment being transferred or standby unit being issued'
    )

    loan_type = fields.Selection(
        selection=[
            ('dept_to_dept', 'Department to Department Transfer'),
            ('bme_standby', 'BME Standby Equipment Issue'),
        ],
        string='Loan Type',
        required=True,
        default='dept_to_dept',
        tracking=True,
        help='Type of loan: inter-department transfer or BME standby equipment issue'
    )

    # ========================================
    # 2. SOURCE (FROM)
    # ========================================
    from_branch_id = fields.Many2one(
        comodel_name='hospital.branch',
        string='From Branch',
        tracking=True,
        help='Source branch where equipment is currently located'
    )

    from_department_id = fields.Many2one(
        comodel_name='hospital.department',
        string='From Department',
        tracking=True,
        help='Source department where equipment is currently located'
    )

    from_ward_id = fields.Many2one(
        comodel_name='hospital.ward',
        string='From Ward',
        tracking=True,
        help='Source ward where equipment is currently located'
    )

    from_location_id = fields.Many2one(
        comodel_name='main.location',
        string='From Location',
        tracking=True,
        help='Specific source location where equipment is currently located'
    )

    # ========================================
    # 3. DESTINATION (TO)
    # ========================================
    to_branch_id = fields.Many2one(
        comodel_name='hospital.branch',
        string='To Branch',
        tracking=True,
        help='Destination branch where equipment will be transferred'
    )

    to_department_id = fields.Many2one(
        comodel_name='hospital.department',
        string='To Department',
        required=True,
        tracking=True,
        help='Destination department where equipment will be transferred'
    )

    to_ward_id = fields.Many2one(
        comodel_name='hospital.ward',
        string='To Ward',
        tracking=True,
        help='Destination ward where equipment will be transferred'
    )

    to_location_id = fields.Many2one(
        comodel_name='main.location',
        string='To Location',
        tracking=True,
        help='Specific destination location where equipment will be transferred'
    )

    # ========================================
    # 4. REQUEST
    # ========================================
    request_user_id = fields.Many2one(
        comodel_name='res.users',
        string='Requested By',
        default=lambda self: self.env.user,
        tracking=True,
        help='User who requested the equipment loan'
    )

    request_date = fields.Datetime(
        string='Request Date',
        default=fields.Datetime.now,
        tracking=True,
        help='Date and time when the loan was requested'
    )

    request_reason = fields.Text(
        string='Request Reason',
        required=True,
        tracking=True,
        help='Reason for requesting the equipment transfer/loan'
    )

    urgency = fields.Selection(
        selection=[
            ('normal', 'Normal'),
            ('urgent', 'Urgent'),
            ('emergency', 'Emergency'),
        ],
        string='Urgency',
        default='normal',
        required=True,
        tracking=True,
        help='Priority level of the equipment loan request'
    )

    # ========================================
    # 5. APPROVAL
    # ========================================
    approved_by_id = fields.Many2one(
        comodel_name='res.users',
        string='Approved By',
        tracking=True,
        readonly=True,
        help='User who approved the loan request'
    )

    approval_date = fields.Datetime(
        string='Approval Date',
        tracking=True,
        readonly=True,
        help='Date and time when the loan was approved'
    )

    approval_remarks = fields.Text(
        string='Approval Remarks',
        tracking=True,
        help='Comments from approver regarding the loan approval'
    )

    # ========================================
    # 6. ISSUE
    # ========================================
    issue_user_id = fields.Many2one(
        comodel_name='res.users',
        string='Issued By (BME)',
        tracking=True,
        help='BME staff who issued the equipment'
    )

    issue_date = fields.Datetime(
        string='Issue Date',
        tracking=True,
        help='Date and time when equipment was issued'
    )

    handover_remarks = fields.Text(
        string='Handover Remarks',
        tracking=True,
        help='Notes during equipment handover'
    )

    condition_at_issue = fields.Selection(
        selection=[
            ('excellent', 'Excellent'),
            ('good', 'Good'),
            ('fair', 'Fair'),
            ('needs_attention', 'Needs Attention'),
        ],
        string='Condition at Issue',
        tracking=True,
        help='Physical condition of equipment at the time of issue'
    )

    handover_to_id = fields.Many2one(
        comodel_name='res.users',
        string='Received By',
        tracking=True,
        help='User who received the equipment at destination'
    )

    # ========================================
    # 7. RETURN
    # ========================================
    expected_return_date = fields.Date(
        string='Expected Return Date',
        tracking=True,
        help='Expected date for equipment return (if applicable)'
    )

    actual_return_date = fields.Date(
        string='Actual Return Date',
        tracking=True,
        help='Actual date when equipment was returned'
    )

    return_user_id = fields.Many2one(
        comodel_name='res.users',
        string='Returned By',
        tracking=True,
        help='User who returned the equipment'
    )

    received_by_id = fields.Many2one(
        comodel_name='res.users',
        string='Received By (BME)',
        tracking=True,
        help='BME staff who received the returned equipment'
    )

    condition_at_return = fields.Selection(
        selection=[
            ('excellent', 'Excellent'),
            ('good', 'Good'),
            ('fair', 'Fair'),
            ('damaged', 'Damaged'),
        ],
        string='Condition at Return',
        tracking=True,
        help='Physical condition of equipment at the time of return'
    )

    return_remarks = fields.Text(
        string='Return Remarks',
        tracking=True,
        help='Notes regarding the equipment return'
    )

    overdue_days = fields.Integer(
        string='Overdue Days',
        compute='_compute_overdue_days',
        store=True,
        help='Number of days the equipment is overdue for return'
    )

    # ========================================
    # 8. STATE
    # ========================================
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('requested', 'Requested'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
            ('issued', 'Issued'),
            ('returned', 'Returned'),
            ('closed', 'Closed'),
        ],
        string='Status',
        default='draft',
        required=True,
        tracking=True,
        help='Current status of the loan transaction'
    )

    # ========================================
    # ADDITIONAL FIELDS
    # ========================================
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True,
        help='Company owning this loan transaction'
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
    @api.depends('expected_return_date', 'actual_return_date', 'state')
    def _compute_overdue_days(self):
        """Compute number of overdue days for equipment return"""
        for record in self:
            if record.state == 'issued' and record.expected_return_date:
                today = fields.Date.context_today(self)
                if today > record.expected_return_date:
                    delta = today - record.expected_return_date
                    record.overdue_days = delta.days
                else:
                    record.overdue_days = 0
            else:
                record.overdue_days = 0

    # ========================================
    # CONSTRAINTS
    # ========================================
    @api.constrains('expected_return_date', 'request_date')
    def _check_return_date(self):
        """Validate expected return date"""
        for record in self:
            if record.expected_return_date and record.request_date:
                request_date_only = record.request_date.date()
                if record.expected_return_date < request_date_only:
                    raise ValidationError(_('Expected Return Date cannot be before Request Date.'))

    @api.constrains('actual_return_date', 'issue_date')
    def _check_actual_return_date(self):
        """Validate actual return date"""
        for record in self:
            if record.actual_return_date and record.issue_date:
                issue_date_only = record.issue_date.date()
                if record.actual_return_date < issue_date_only:
                    raise ValidationError(_('Actual Return Date cannot be before Issue Date.'))

    @api.constrains('from_department_id', 'to_department_id')
    def _check_departments(self):
        """Ensure from and to departments are different for dept_to_dept transfers"""
        for record in self:
            if record.loan_type == 'dept_to_dept':
                if record.from_department_id and record.to_department_id:
                    if record.from_department_id.id == record.to_department_id.id:
                        raise ValidationError(_(
                            'Source and destination departments must be different for department-to-department transfers.'
                        ))

    # ========================================
    # ONCHANGE METHODS
    # ========================================
    @api.onchange('equipment_id')
    def _onchange_equipment_id(self):
        """Auto-populate source location from equipment's current location"""
        if self.equipment_id:
            self.from_branch_id = self.equipment_id.branch_id
            self.from_department_id = self.equipment_id.department_id
            self.from_ward_id = self.equipment_id.ward_id
            self.from_location_id = self.equipment_id.location_id if hasattr(self.equipment_id, 'location_id') else False

    @api.onchange('loan_type')
    def _onchange_loan_type(self):
        """Clear source fields for BME standby equipment"""
        if self.loan_type == 'bme_standby':
            # For BME standby, source is BME department
            self.from_department_id = False
            self.from_ward_id = False
            self.from_location_id = False

    @api.onchange('to_department_id')
    def _onchange_to_department_id(self):
        """Filter destination wards by department"""
        if self.to_department_id:
            return {
                'domain': {
                    'to_ward_id': [('department_id', '=', self.to_department_id.id)]
                }
            }
        else:
            self.to_ward_id = False

    # ========================================
    # ORM METHODS
    # ========================================
    @api.model_create_multi
    def create(self, vals_list):
        """Override create to auto-generate sequence"""
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('asset.loan') or 'New'
        return super(AssetLoan, self).create(vals_list)

    def unlink(self):
        """Prevent deletion of non-draft loans"""
        for record in self:
            if record.state not in ['draft', 'rejected']:
                raise UserError(_('You cannot delete a loan that is not in Draft or Rejected state.'))
        return super(AssetLoan, self).unlink()

    # ========================================
    # ACTION METHODS
    # ========================================
    def action_request(self):
        """Submit loan request for approval"""
        for record in self:
            if not record.equipment_id:
                raise UserError(_('Please select an equipment before submitting the request.'))
            if not record.to_department_id:
                raise UserError(_('Please select a destination department before submitting.'))
            if not record.request_reason:
                raise UserError(_('Please provide a reason for the loan request.'))

            record.write({
                'state': 'requested'
            })

            # Send notification to BME for approval
            record._send_bme_notification(
                subject=_('Equipment Loan Request Pending Approval'),
                message=_(
                    'Equipment Loan Request %s for equipment %s is pending approval.\n'
                    'Loan Type: %s\n'
                    'Urgency: %s\n'
                    'Requested by: %s\n'
                    'Reason: %s'
                ) % (
                    record.name,
                    record.equipment_id.name,
                    dict(record._fields['loan_type'].selection).get(record.loan_type),
                    dict(record._fields['urgency'].selection).get(record.urgency),
                    record.request_user_id.name,
                    record.request_reason
                )
            )

            # Post message in chatter
            record.message_post(
                body=_('Loan request submitted for approval by %s.') % self.env.user.name,
                subject=_('Loan Request Submitted')
            )

    def action_approve(self):
        """Approve loan request"""
        for record in self:
            if record.state != 'requested':
                raise UserError(_('Only requested loans can be approved.'))

            record.write({
                'state': 'approved',
                'approved_by_id': self.env.user.id,
                'approval_date': fields.Datetime.now(),
            })

            # Send notification to requester
            if record.request_user_id:
                record._send_notification(
                    user=record.request_user_id,
                    subject=_('Equipment Loan Request Approved'),
                    message=_(
                        'Your equipment loan request %s has been approved.\n'
                        'Equipment: %s\n'
                        'Approved by: %s\n'
                        'Remarks: %s'
                    ) % (
                        record.name,
                        record.equipment_id.name,
                        self.env.user.name,
                        record.approval_remarks or 'N/A'
                    )
                )

            # Post message in chatter
            record.message_post(
                body=_('Loan request approved by %s. %s') % (
                    self.env.user.name,
                    record.approval_remarks or ''
                ),
                subject=_('Loan Approved')
            )

    def action_reject(self):
        """Reject loan request"""
        for record in self:
            if record.state != 'requested':
                raise UserError(_('Only requested loans can be rejected.'))

            if not record.approval_remarks:
                raise UserError(_('Please provide remarks for rejection.'))

            record.write({
                'state': 'rejected',
                'approved_by_id': self.env.user.id,
                'approval_date': fields.Datetime.now(),
            })

            # Send notification to requester
            if record.request_user_id:
                record._send_notification(
                    user=record.request_user_id,
                    subject=_('Equipment Loan Request Rejected'),
                    message=_(
                        'Your equipment loan request %s has been rejected.\n'
                        'Equipment: %s\n'
                        'Rejected by: %s\n'
                        'Reason: %s'
                    ) % (
                        record.name,
                        record.equipment_id.name,
                        self.env.user.name,
                        record.approval_remarks or 'N/A'
                    )
                )

            # Post message in chatter
            record.message_post(
                body=_('Loan request rejected by %s. Reason: %s') % (
                    self.env.user.name,
                    record.approval_remarks
                ),
                subject=_('Loan Rejected')
            )

    def action_issue(self):
        """BME issues equipment - handover to destination"""
        for record in self:
            if record.state != 'approved':
                raise UserError(_('Only approved loans can be issued.'))

            if not record.condition_at_issue:
                raise UserError(_('Please specify the condition of equipment at issue.'))

            if not record.handover_to_id:
                raise UserError(_('Please specify who is receiving the equipment.'))

            record.write({
                'state': 'issued',
                'issue_user_id': self.env.user.id,
                'issue_date': fields.Datetime.now(),
            })

            # Update equipment location
            record._update_equipment_location()

            # Send notification to receiving user
            if record.handover_to_id:
                record._send_notification(
                    user=record.handover_to_id,
                    subject=_('Equipment Issued for Loan'),
                    message=_(
                        'Equipment %s has been issued to your department.\n'
                        'Loan Reference: %s\n'
                        'Condition: %s\n'
                        'Expected Return Date: %s\n'
                        'Issued by: %s\n'
                        'Remarks: %s'
                    ) % (
                        record.equipment_id.name,
                        record.name,
                        dict(record._fields['condition_at_issue'].selection).get(record.condition_at_issue),
                        record.expected_return_date or 'N/A',
                        self.env.user.name,
                        record.handover_remarks or 'N/A'
                    )
                )

            # Send notification to destination department HOD
            if record.to_department_id and record.to_department_id.hod_id:
                record._send_notification(
                    user=record.to_department_id.hod_id,
                    subject=_('Equipment Transferred to Your Department'),
                    message=_(
                        'Equipment %s has been transferred to your department.\n'
                        'Loan Reference: %s\n'
                        'From: %s\n'
                        'Received by: %s\n'
                        'Condition: %s'
                    ) % (
                        record.equipment_id.name,
                        record.name,
                        record.from_department_id.name if record.from_department_id else 'BME',
                        record.handover_to_id.name,
                        dict(record._fields['condition_at_issue'].selection).get(record.condition_at_issue)
                    )
                )

            # Post message in chatter
            record.message_post(
                body=_('Equipment issued by %s to %s. Condition: %s') % (
                    self.env.user.name,
                    record.handover_to_id.name,
                    dict(record._fields['condition_at_issue'].selection).get(record.condition_at_issue)
                ),
                subject=_('Equipment Issued')
            )

    def action_return(self):
        """Return equipment to BME"""
        for record in self:
            if record.state != 'issued':
                raise UserError(_('Only issued equipment can be returned.'))

            if not record.condition_at_return:
                raise UserError(_('Please specify the condition of equipment at return.'))

            if not record.return_user_id:
                raise UserError(_('Please specify who is returning the equipment.'))

            record.write({
                'state': 'returned',
                'actual_return_date': fields.Date.context_today(self),
                'received_by_id': self.env.user.id,
            })

            # Update equipment location back to original or BME
            record._update_equipment_location_on_return()

            # Send notification to requester
            if record.request_user_id:
                record._send_notification(
                    user=record.request_user_id,
                    subject=_('Equipment Loan Returned'),
                    message=_(
                        'Equipment %s has been returned.\n'
                        'Loan Reference: %s\n'
                        'Return Date: %s\n'
                        'Condition: %s\n'
                        'Returned by: %s\n'
                        'Remarks: %s'
                    ) % (
                        record.equipment_id.name,
                        record.name,
                        record.actual_return_date,
                        dict(record._fields['condition_at_return'].selection).get(record.condition_at_return),
                        record.return_user_id.name,
                        record.return_remarks or 'N/A'
                    )
                )

            # Check if damaged
            if record.condition_at_return == 'damaged':
                record._send_bme_notification(
                    subject=_('Damaged Equipment Returned'),
                    message=_(
                        'ALERT: Equipment %s has been returned in DAMAGED condition.\n'
                        'Loan Reference: %s\n'
                        'Return Date: %s\n'
                        'Returned by: %s\n'
                        'Remarks: %s'
                    ) % (
                        record.equipment_id.name,
                        record.name,
                        record.actual_return_date,
                        record.return_user_id.name,
                        record.return_remarks or 'N/A'
                    )
                )

            # Post message in chatter
            record.message_post(
                body=_('Equipment returned by %s. Condition: %s. Received by: %s') % (
                    record.return_user_id.name,
                    dict(record._fields['condition_at_return'].selection).get(record.condition_at_return),
                    self.env.user.name
                ),
                subject=_('Equipment Returned')
            )

    def action_close(self):
        """Close loan record"""
        for record in self:
            if record.state not in ['returned', 'rejected']:
                raise UserError(_('Only returned or rejected loans can be closed.'))

            record.write({
                'state': 'closed'
            })

            # Post message in chatter
            record.message_post(
                body=_('Loan record closed by %s.') % self.env.user.name,
                subject=_('Loan Closed')
            )

    def action_reset_to_draft(self):
        """Reset loan to draft state"""
        for record in self:
            if record.state not in ['requested', 'rejected']:
                raise UserError(_('Only requested or rejected loans can be reset to draft.'))

            record.write({
                'state': 'draft',
                'approved_by_id': False,
                'approval_date': False,
                'approval_remarks': False,
            })

            # Post message in chatter
            record.message_post(
                body=_('Loan reset to draft by %s.') % self.env.user.name,
                subject=_('Reset to Draft')
            )

    # ========================================
    # LOCATION UPDATE METHODS
    # ========================================
    def _update_equipment_location(self):
        """Update equipment location when issued"""
        self.ensure_one()

        if not self.equipment_id:
            return

        location_vals = {}

        if self.to_branch_id:
            location_vals['branch_id'] = self.to_branch_id.id
        if self.to_department_id:
            location_vals['department_id'] = self.to_department_id.id
        if self.to_ward_id:
            location_vals['ward_id'] = self.to_ward_id.id
        if self.to_location_id:
            location_vals['location_id'] = self.to_location_id.id

        if location_vals:
            self.equipment_id.write(location_vals)

            # Log location change in equipment chatter
            self.equipment_id.message_post(
                body=_('Equipment transferred via loan %s to %s.') % (
                    self.name,
                    self.to_department_id.name
                ),
                subject=_('Equipment Location Updated')
            )

    def _update_equipment_location_on_return(self):
        """Update equipment location when returned"""
        self.ensure_one()

        if not self.equipment_id:
            return

        location_vals = {}

        # For BME standby, return to BME (clear location fields)
        if self.loan_type == 'bme_standby':
            location_vals = {
                'department_id': False,
                'ward_id': False,
                'location_id': False,
            }
        else:
            # For dept-to-dept, return to original source location
            if self.from_branch_id:
                location_vals['branch_id'] = self.from_branch_id.id
            if self.from_department_id:
                location_vals['department_id'] = self.from_department_id.id
            if self.from_ward_id:
                location_vals['ward_id'] = self.from_ward_id.id
            if self.from_location_id:
                location_vals['location_id'] = self.from_location_id.id

        if location_vals:
            self.equipment_id.write(location_vals)

            # Log location change in equipment chatter
            self.equipment_id.message_post(
                body=_('Equipment returned from loan %s.') % self.name,
                subject=_('Equipment Location Updated - Returned')
            )

    # ========================================
    # NOTIFICATION METHODS
    # ========================================
    def _send_notification(self, user, subject, message):
        """Send notification to specific user"""
        self.ensure_one()

        if not user:
            return

        # Create activity for the user
        activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
        if activity_type:
            self.activity_schedule(
                activity_type_id=activity_type.id,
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

    def _send_bme_notification(self, subject, message):
        """Send notification to BME team"""
        self.ensure_one()

        # Get BME users from security group
        bme_group = self.env.ref(
            'aitc_hospital_asset_management.group_hospital_asset_bme',
            raise_if_not_found=False
        )

        if bme_group:
            for user in bme_group.users:
                self._send_notification(user, subject, message)
        else:
            # Fallback: post message in chatter
            self.message_post(
                body=message,
                subject=subject,
                message_type='notification',
                subtype_xmlid='mail.mt_comment',
            )

    # ========================================
    # CRON METHODS
    # ========================================
    @api.model
    def _cron_check_overdue(self):
        """Cron job to check overdue loans and create alerts"""
        today = fields.Date.context_today(self)

        # Find overdue loans
        overdue_loans = self.search([
            ('state', '=', 'issued'),
            ('expected_return_date', '<', today),
        ])

        for loan in overdue_loans:
            # Calculate overdue days
            overdue_days = (today - loan.expected_return_date).days

            # Send alert to destination department
            if loan.to_department_id and loan.to_department_id.hod_id:
                loan._send_notification(
                    user=loan.to_department_id.hod_id,
                    subject=_('Overdue Equipment Loan Alert'),
                    message=_(
                        'Equipment %s is overdue for return by %d days.\n'
                        'Loan Reference: %s\n'
                        'Expected Return Date: %s\n'
                        'Please arrange for immediate return.'
                    ) % (
                        loan.equipment_id.name,
                        overdue_days,
                        loan.name,
                        loan.expected_return_date
                    )
                )

            # Send alert to BME
            loan._send_bme_notification(
                subject=_('Overdue Equipment Loan Alert'),
                message=_(
                    'Equipment %s is overdue for return by %d days.\n'
                    'Loan Reference: %s\n'
                    'Expected Return Date: %s\n'
                    'Department: %s\n'
                    'Received by: %s'
                ) % (
                    loan.equipment_id.name,
                    overdue_days,
                    loan.name,
                    loan.expected_return_date,
                    loan.to_department_id.name,
                    loan.handover_to_id.name if loan.handover_to_id else 'N/A'
                )
            )

        return True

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
