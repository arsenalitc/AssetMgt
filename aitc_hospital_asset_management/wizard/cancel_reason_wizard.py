# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class MaintenanceRequestCancelWizard(models.TransientModel):
    """Wizard for entering cancel reason when archiving work orders"""
    _name = 'maintenance.request.cancel.wizard'
    _description = 'Work Order Cancel Wizard'

    reason = fields.Text(
        string='Cancel Reason',
        required=True,
        help='Enter the reason for cancelling this work order'
    )

    def action_confirm_cancel(self):
        """Confirm cancellation and write reason to maintenance request"""
        self.ensure_one()

        # Get the active maintenance request from context
        active_id = self.env.context.get('active_id')
        if not active_id:
            raise ValidationError(_('No work order found to cancel.'))

        # Get the maintenance request record
        maintenance_request = self.env['maintenance.request'].browse(active_id)

        if not maintenance_request.exists():
            raise ValidationError(_('The work order does not exist.'))

        # Write the cancel reason
        maintenance_request.write({
            'cancel_reason': self.reason,
            'active': False,
        })

        # Log the cancellation in chatter
        maintenance_request.message_post(
            body=_('Work Order Cancelled<br/><strong>Reason:</strong> %s') % self.reason,
            message_type='notification',
            subtype_xmlid='mail.mt_note',
        )

        return {'type': 'ir.actions.act_window_close'}
