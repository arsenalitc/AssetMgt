# Hospital Asset Management System - Odoo 19 Migration & Enhancement Plan

## Executive Summary

This document outlines the comprehensive plan to migrate the existing `mm_maintenance` module from **Odoo 17 Community** to **Odoo 19 Community**, while adding significant new functionality as specified in the FRS (Functional Requirements Specification) for **Hospital Biomedical Engineering (BME) Department** asset management.

### Current State (Odoo 17)
- **Module**: mm_maintenance (Arsenal Plant Maintenance)
- **Version**: 17.0.1.32
- **Models**: 38 total (4 transactional, 1 staging, 9 master, 1 dashboard, 24 SQL analysis views)
- **Production Data**: 26,000+ maintenance requests, 2,882 equipment records
- **Asset Types**: Medical Equipment, Tools, IMD (Inspection/Measurement/Diagnostic), Building, IT

### Target State (Odoo 19)
- **New Module Name**: `aitc_hospital_asset_management`
- **Target Version**: 19.0.1.0
- **Target Users**: BME Department, Hospital Management, Department HODs, Quality Department, Security
- **Significant Feature Additions** (per FRS gap analysis)

---

## Part 1: Gap Analysis Summary

Based on the FRS mapping, the following features need to be developed:

### 1.1 Fully Available (No Changes Required)
| Feature | Existing Implementation |
|---------|------------------------|
| Equipment grouping & filtering | maintenance.equipment with department_id, branch_id, ward_id |
| QR/Barcode scanning | qr_scan_many2one.js OWL widget |
| Work order lifecycle | 7-stage workflow with role-based transitions |
| Breakdown tracking | defect, break_down, break_reason, action_taken fields |
| Spare replacement tracking | spare.replacement.line model |
| PM scheduling | CRON _update_pm() with auto work order generation |
| Email notifications | mail.thread integration with templates |
| Dashboard KPIs | 34 tiles with real-time computation |
| Analytics views | 24 SQL analysis views for MTBF/MTTR |
| Asset history | mail.thread chatter with full audit trail |

### 1.2 Partially Available (Enhancement Required)
| Feature | Current State | Gap |
|---------|--------------|-----|
| Asset registration | Basic equipment fields | Missing: PO lifecycle, warranty tracking, handing over form, child/sub-asset hierarchy |
| Contract status filters | equip_type only | Missing: AMC/CMC/Warranty/Rental/Condemnation status |
| Equipment details | name, make, model, serial | Missing: purchase_date, warranty_expiry, vendor_id, purchase_cost, installation_date |
| Calibration tracking | maintenance_type='imd' exists | Missing: calibration certificate tracking, external agency management, due alerts |
| Spare inventory | spare names per work order | Missing: full inventory, stock levels, reorder points |
| Mobile interface | Responsive web UI | No native app, PWA-capable |

### 1.3 Needs Development (New Features)
| Feature | Description | Priority |
|---------|-------------|----------|
| **Contract Management** | AMC/CMC contract model with lifecycle, renewal tracking, expiry alerts | HIGH |
| **Handing Over Form** | Asset handover workflow linked to installation work orders | HIGH |
| **Condemnation Module** | Committee approval workflow, disposal tracking, financial write-off | HIGH |
| **Gate Pass Module** | External repair tracking with security check-in/check-out | MEDIUM |
| **Incident Reporting** | Adverse event module with Quality dept integration | MEDIUM |
| **Internal Loan** | Department-to-department asset transfer tracking | MEDIUM |
| **BME Stores/Inventory** | BME sub-stores management with Central Pharmacy integration | MEDIUM |
| **Bill Submission** | Accounts department integration for contract billing | LOW |
| **Procurement Integration** | CAPEX equipment indent workflow with approvals | LOW |
| **SMS Notifications** | SMS gateway integration (SMS Country) | LOW |
| **Statutory Compliance** | AERB (Radiology), PNDT (Ultrasound/Echo), Blood Bank licensing | LOW |

---

## Part 2: Odoo 17 to 19 Migration Changes

### 2.1 Breaking Changes in Odoo 18/19

| Change | Impact | Migration Action |
|--------|--------|------------------|
| **OWL 2 → OWL 3** | QR scanner widget | Rewrite qr_scan_many2one.js using OWL 3 syntax |
| **Asset bundling** | assets declaration | Update __manifest__.py asset declarations |
| **Form view arch** | View definitions | Update XML namespace and widget syntax |
| **Kanban views** | Dashboard tiles | Update kanban template syntax |
| **Search panel** | Filter UI | Update search view definitions |
| **Mail thread** | Chatter changes | Review mail.thread integration |
| **Security** | Record rules | Verify domain syntax compatibility |
| **Reports** | QWeb changes | Update PDF report templates |

### 2.2 Deprecated Features to Update

| Deprecated | Replacement |
|------------|-------------|
| `@api.multi` | Already removed in Odoo 17 - N/A |
| `@api.one` | Already removed - N/A |
| `fields.Date.from_string()` | Use `fields.Date.to_date()` |
| `fields.Datetime.from_string()` | Use `fields.Datetime.to_datetime()` |
| `<tree editable="">` | Review tree view editability |
| Widget deprecations | Check field widgets compatibility |

### 2.3 OWL 3 Migration (Critical)

The QR scanner widget must be rewritten:

**Current (OWL 2):**
```javascript
/** @odoo-module */
import { registry } from "@web/core/registry";
import { Many2OneField } from "@web/views/fields/many2one/many2one_field";
// OWL 2 syntax
```

**Required (OWL 3):**
```javascript
/** @odoo-module */
import { Component, useState, onMounted } from "@odoo/owl";
import { registry } from "@web/core/registry";
// OWL 3 syntax with new component lifecycle
```

---

## Part 3: New Module Structure

### 3.1 Module Organization

```
aitc_hospital_asset_management/
├── __init__.py
├── __manifest__.py
├── controllers/
│   └── __init__.py
├── data/
│   ├── mail_data.xml
│   ├── sequences.xml
│   ├── dashboard_data.xml
│   └── cron_jobs.xml
├── models/
│   ├── __init__.py
│   ├── asset_equipment.py          # Extended equipment model
│   ├── asset_contract.py           # NEW: Contract management
│   ├── asset_handover.py           # NEW: Handing over form
│   ├── asset_condemnation.py       # NEW: Condemnation workflow
│   ├── asset_gate_pass.py          # NEW: Gate pass tracking
│   ├── asset_incident.py           # NEW: Incident reporting
│   ├── asset_loan.py               # NEW: Internal loan (Dept to Dept)
│   ├── asset_bme_stores.py         # NEW: BME sub-stores inventory
│   ├── maintenance_request.py      # Enhanced work orders (BME tickets)
│   ├── maintenance_analysis.py     # SQL analysis views
│   ├── maintenance_dashboard.py    # KPI dashboard
│   └── master.py                   # Master data models
├── report/
│   ├── work_order_report.xml
│   ├── handover_form_report.xml
│   ├── gate_pass_report.xml
│   └── condemnation_report.xml
├── security/
│   ├── security_groups.xml
│   ├── ir.model.access.csv
│   └── record_rules.xml
├── static/
│   └── src/
│       ├── css/
│       │   ├── dashboard.css
│       │   └── qr_scan.css
│       └── js/
│           └── qr_scanner_widget.js  # OWL 3 rewrite
├── views/
│   ├── equipment_views.xml
│   ├── contract_views.xml
│   ├── handover_views.xml
│   ├── condemnation_views.xml
│   ├── gate_pass_views.xml
│   ├── incident_views.xml
│   ├── loan_views.xml
│   ├── bme_stores_views.xml
│   ├── work_order_views.xml        # BME work orders/tickets
│   ├── dashboard_views.xml
│   ├── analysis_views.xml
│   └── menu_views.xml
└── wizard/
    ├── __init__.py
    └── cancel_reason_wizard.py
```

### 3.2 New Models Design

#### 3.2.1 Contract Management (`asset.contract`)

```python
class AssetContract(models.Model):
    _name = 'asset.contract'
    _description = 'Asset Contract (AMC/CMC)'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Contract Reference', required=True)
    contract_type = fields.Selection([
        ('warranty', 'Warranty'),
        ('amc', 'AMC'),
        ('cmc', 'CMC'),
        ('rental', 'Rental'),
    ], required=True)
    equipment_ids = fields.Many2many('maintenance.equipment')
    vendor_id = fields.Many2one('res.partner', 'Vendor')
    start_date = fields.Date('Start Date', required=True)
    end_date = fields.Date('End Date', required=True)
    contract_value = fields.Monetary('Contract Value')
    currency_id = fields.Many2one('res.currency')
    escalation_type = fields.Selection([
        ('fixed', 'Fixed Amount'),
        ('percentage', 'Percentage'),
    ])
    escalation_value = fields.Float('Escalation Value')
    renewal_reminder_days = fields.Integer('Reminder Days Before Expiry', default=60)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('renewed', 'Renewed'),
    ])
    exclusion_ids = fields.One2many('asset.contract.exclusion', 'contract_id')
    # Linked work orders
    maintenance_request_ids = fields.One2many('maintenance.request', 'contract_id')
```

#### 3.2.2 Handing Over Form (`asset.handover`)

```python
class AssetHandover(models.Model):
    _name = 'asset.handover'
    _description = 'Asset Handing Over Form'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Handover Reference', readonly=True)
    equipment_id = fields.Many2one('maintenance.equipment', required=True)
    installation_request_id = fields.Many2one('maintenance.request', 'Installation Work Order')

    # Asset Details (auto-populated from PO/Invoice/Installation Report)
    asset_name = fields.Char(related='equipment_id.asset_name')
    asset_type = fields.Char(related='equipment_id.asset_classification')
    make = fields.Char(related='equipment_id.make')
    model = fields.Char(related='equipment_id.model')
    serial_no = fields.Char(related='equipment_id.serial_mo')
    mrp = fields.Monetary(related='equipment_id.mrp')
    purchase_price = fields.Monetary(related='equipment_id.purchase_cost')
    vendor_id = fields.Many2one(related='equipment_id.vendor_id')

    # Handover Details
    handover_date = fields.Date('Handover Date')
    branch_id = fields.Many2one('hospital.branch', 'Hospital Branch')
    block_id = fields.Many2one('hospital.block', 'Block')
    floor_id = fields.Many2one('hospital.floor', 'Floor')
    department_id = fields.Many2one('hospital.department', 'Department')
    location_id = fields.Many2one('main.location', 'Location')

    # Accessories, Probes, Attachments & Consumables
    accessory_ids = fields.One2many('asset.handover.accessory', 'handover_id', 'Accessories')
    probe_ids = fields.One2many('asset.handover.probe', 'handover_id', 'Probes/Attachments')
    consumable_ids = fields.One2many('asset.handover.consumable', 'handover_id', 'Consumables')

    # PMS and Calibration Schedule
    pms_schedule = fields.Text('PMS Schedule')
    calibration_schedule = fields.Text('Calibration Schedule')

    # Warranty & Contract Details
    warranty_start_date = fields.Date('Warranty Start')
    warranty_end_date = fields.Date('Warranty End')
    contract_type = fields.Selection([
        ('bme', 'BME Maintained'),
        ('amc', 'AMC'),
        ('cmc', 'CMC'),
        ('rental', 'Rental'),
    ])
    contract_start_date = fields.Date('Contract Start')
    contract_end_date = fields.Date('Contract End')

    # Acknowledgements (Multi-level as per FRS)
    # BME Manager fills details
    bme_manager_id = fields.Many2one('res.users', 'BME Manager')
    bme_acknowledged = fields.Boolean()
    bme_ack_date = fields.Datetime()

    # End User (Technician/Incharge Sister)
    end_user_id = fields.Many2one('res.users', 'End User (Incharge)')
    end_user_acknowledged = fields.Boolean()
    end_user_ack_date = fields.Datetime()

    # Department HOD (Intensivist/Nursing Superintendent)
    hod_id = fields.Many2one('res.users', 'Department HOD')
    hod_acknowledged = fields.Boolean()
    hod_ack_date = fields.Datetime()

    state = fields.Selection([
        ('draft', 'Draft'),
        ('pending_bme', 'Pending BME Manager'),
        ('pending_user', 'Pending End User Acknowledgement'),
        ('pending_hod', 'Pending HOD Acknowledgement'),
        ('completed', 'Completed'),
    ])

    # Notes:
    # - Handing over form auto-generated from installation work order
    # - SMS/Email notification sent to End User, HOD, Nursing Superintendent
    # - Form saved in asset history once completed
```

#### 3.2.3 Condemnation Module (`asset.condemnation`)

```python
class AssetCondemnation(models.Model):
    _name = 'asset.condemnation'
    _description = 'Asset Condemnation'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Condemnation Reference', readonly=True)
    equipment_id = fields.Many2one('maintenance.equipment', required=True)
    request_id = fields.Many2one('maintenance.request', 'Related Work Order')

    reason = fields.Text('Reason for Condemnation', required=True)
    condemnation_date = fields.Date('Condemnation Date')

    # Financial
    book_value = fields.Monetary('Book Value')
    scrap_value = fields.Monetary('Estimated Scrap Value')
    currency_id = fields.Many2one('res.currency')

    # Committee Approval Workflow
    committee_members = fields.Many2many('res.users', string='Committee Members')

    bme_approval = fields.Boolean('BME Approval')
    bme_approver_id = fields.Many2one('res.users')
    bme_approval_date = fields.Datetime()

    hod_approval = fields.Boolean('HOD Approval')
    hod_approver_id = fields.Many2one('res.users')
    hod_approval_date = fields.Datetime()

    admin_approval = fields.Boolean('Admin Approval')
    admin_approver_id = fields.Many2one('res.users')
    admin_approval_date = fields.Datetime()

    management_approval = fields.Boolean('Management Approval')
    management_approver_id = fields.Many2one('res.users')
    management_approval_date = fields.Datetime()

    # Disposal
    disposal_method = fields.Selection([
        ('auction', 'Auction'),
        ('scrap', 'Scrap'),
        ('donate', 'Donation'),
        ('trade_in', 'Trade-in'),
    ])
    disposal_date = fields.Date()
    disposal_value = fields.Monetary()

    state = fields.Selection([
        ('draft', 'Draft'),
        ('pending_bme', 'Pending BME Approval'),
        ('pending_hod', 'Pending HOD Approval'),
        ('pending_admin', 'Pending Admin Approval'),
        ('pending_mgmt', 'Pending Management Approval'),
        ('approved', 'Approved'),
        ('disposed', 'Disposed'),
        ('rejected', 'Rejected'),
    ])
```

#### 3.2.4 Gate Pass Module (`asset.gate.pass`)

```python
class AssetGatePass(models.Model):
    _name = 'asset.gate.pass'
    _description = 'Asset Gate Pass'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Gate Pass Number', readonly=True)
    gate_pass_type = fields.Selection([
        ('returnable', 'Returnable'),
        ('non_returnable', 'Non-Returnable'),
    ], required=True)

    equipment_id = fields.Many2one('maintenance.equipment')
    spare_ids = fields.One2many('asset.gate.pass.item', 'gate_pass_id')
    request_id = fields.Many2one('maintenance.request', 'Related Work Order')

    vendor_id = fields.Many2one('res.partner', 'Service Provider')
    purpose = fields.Text('Purpose')
    expected_return_date = fields.Date('Expected Return Date')

    # Approvals
    bme_approval = fields.Boolean()
    bme_approver_id = fields.Many2one('res.users')
    hod_approval = fields.Boolean()
    hod_approver_id = fields.Many2one('res.users')
    admin_approval = fields.Boolean()
    admin_approver_id = fields.Many2one('res.users')

    # Security Check
    security_checkout_id = fields.Many2one('res.users', 'Security Check-Out By')
    checkout_date = fields.Datetime('Check-Out Date/Time')
    security_checkin_id = fields.Many2one('res.users', 'Security Check-In By')
    checkin_date = fields.Datetime('Check-In Date/Time')

    state = fields.Selection([
        ('draft', 'Draft'),
        ('pending_approval', 'Pending Approval'),
        ('approved', 'Approved'),
        ('checked_out', 'Checked Out'),
        ('checked_in', 'Checked In'),
        ('closed', 'Closed'),
    ])
```

#### 3.2.5 Incident Reporting (`asset.incident`)

```python
class AssetIncident(models.Model):
    _name = 'asset.incident'
    _description = 'Asset Incident Report'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Incident Reference', readonly=True)
    equipment_id = fields.Many2one('maintenance.equipment', required=True)
    request_id = fields.Many2one('maintenance.request', 'Related Work Order')

    incident_date = fields.Datetime('Incident Date/Time', required=True)
    incident_type = fields.Selection([
        ('malfunction', 'Equipment Malfunction'),
        ('safety', 'Safety Incident'),
        ('quality', 'Quality Issue'),
        ('other', 'Other'),
    ])

    description = fields.Text('Incident Description', required=True)
    immediate_action = fields.Text('Immediate Action Taken')

    affected_patient = fields.Boolean('Patient Affected')
    patient_details = fields.Text('Patient Details')

    # Quality Department Integration
    quality_user_id = fields.Many2one('res.users', 'Quality Representative')
    quality_acknowledged = fields.Boolean()
    quality_ack_date = fields.Datetime()
    quality_remarks = fields.Text()

    # Investigation
    root_cause = fields.Text('Root Cause Analysis')
    corrective_action = fields.Text('Corrective Action')
    preventive_action = fields.Text('Preventive Action')

    state = fields.Selection([
        ('draft', 'Draft'),
        ('reported', 'Reported'),
        ('acknowledged', 'Quality Acknowledged'),
        ('investigating', 'Under Investigation'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    ])
```

#### 3.2.6 Internal Loan (`asset.loan`)

```python
class AssetLoan(models.Model):
    _name = 'asset.loan'
    _description = 'Internal Asset Loan (Standby Equipment)'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Loan Reference', readonly=True)
    equipment_id = fields.Many2one('maintenance.equipment', 'Standby Equipment', required=True)

    loan_type = fields.Selection([
        ('dept_to_dept', 'Department to Department'),
        ('bme_standby', 'BME Standby Issue to Department'),
    ])

    # From (Source)
    from_department_id = fields.Many2one('hospital.department', 'From Department')
    from_branch_id = fields.Many2one('hospital.branch', 'From Branch')
    from_location_id = fields.Many2one('main.location', 'From Location')

    # To (Destination)
    to_department_id = fields.Many2one('hospital.department', 'To Department')
    to_branch_id = fields.Many2one('hospital.branch', 'To Branch')
    to_location_id = fields.Many2one('main.location', 'To Location')

    # Request
    request_user_id = fields.Many2one('res.users', 'Requested By')
    request_date = fields.Datetime('Request Date')
    request_reason = fields.Text('Reason for Request')

    # Approval
    approved_by_id = fields.Many2one('res.users', 'Approved By')
    approval_date = fields.Datetime('Approval Date')

    # Issue
    issue_user_id = fields.Many2one('res.users', 'Issued By (BME)')
    issue_date = fields.Datetime('Issue Date')
    handover_remarks = fields.Text('Handover Remarks')

    # Return
    expected_return_date = fields.Date('Expected Return')
    actual_return_date = fields.Date('Actual Return')
    return_user_id = fields.Many2one('res.users', 'Returned By')
    received_user_id = fields.Many2one('res.users', 'Received By (BME)')
    return_condition = fields.Text('Return Condition Remarks')

    state = fields.Selection([
        ('draft', 'Draft'),
        ('requested', 'Requested'),
        ('approved', 'Approved'),
        ('issued', 'Issued'),
        ('returned', 'Returned'),
        ('closed', 'Closed'),
    ])

    # Notes:
    # - BME Department notified when asset transferred between departments
    # - Transfer history saved in asset history
    # - Report generated for list of transfers
```

### 3.3 Extended Equipment Model (Hospital Medical Equipment)

```python
class MaintenanceEquipment(models.Model):
    _inherit = 'maintenance.equipment'

    # === EXTENDED FIELDS FOR HOSPITAL ASSET MANAGEMENT ===

    # Asset Classification
    asset_classification = fields.Selection([
        ('diagnostic', 'Diagnostic Equipment'),
        ('therapeutic', 'Therapeutic Equipment'),
        ('life_support', 'Life Support Equipment'),
        ('monitoring', 'Patient Monitoring'),
        ('laboratory', 'Laboratory Equipment'),
        ('imaging', 'Imaging Equipment'),
        ('surgical', 'Surgical Equipment'),
        ('other', 'Other Medical Equipment'),
    ])

    # Hospital Location Hierarchy
    branch_id = fields.Many2one('hospital.branch', 'Hospital Branch/Center')
    block_id = fields.Many2one('hospital.block', 'Block')
    floor_id = fields.Many2one('hospital.floor', 'Floor')
    department_id = fields.Many2one('hospital.department', 'Department')
    ward_id = fields.Many2one('hospital.ward', 'Ward/Unit')

    # Purchase & Financial (from Central Pharmacy/BME Sub-stores)
    purchase_date = fields.Date('Purchase Date')
    purchase_order_ref = fields.Char('PO Reference')
    invoice_ref = fields.Char('Invoice Reference')
    mrp = fields.Monetary('MRP of Asset')
    purchase_cost = fields.Monetary('Purchased Price')
    currency_id = fields.Many2one('res.currency')
    vendor_id = fields.Many2one('res.partner', 'Vendor')
    vendor_email = fields.Char(related='vendor_id.email')
    vendor_phone = fields.Char(related='vendor_id.phone')

    # Warranty
    warranty_start_date = fields.Date('Warranty Start')
    warranty_end_date = fields.Date('Warranty End')
    warranty_status = fields.Selection([
        ('under_warranty', 'Under Warranty'),
        ('expired', 'Expired'),
        ('not_applicable', 'N/A'),
    ], compute='_compute_warranty_status', store=True)

    # Contract Status (AMC/CMC/BME/Rental)
    contract_status = fields.Selection([
        ('warranty', 'Under Warranty'),
        ('amc', 'Under AMC'),
        ('cmc', 'Under CMC'),
        ('bme', 'BME Maintained'),
        ('rental', 'Rental'),
        ('condemned', 'Condemned'),
    ], compute='_compute_contract_status', store=True)
    current_contract_id = fields.Many2one('asset.contract', compute='_compute_current_contract')

    # Installation & Registration
    registration_date = fields.Date('Registration Date in CAS')
    installation_date = fields.Date('Installation Date')
    installation_request_id = fields.Many2one('maintenance.request', 'Installation Work Order')
    handover_id = fields.Many2one('asset.handover', 'Handing Over Form')

    # Sub-Asset Hierarchy (Parent/Child - e.g., Ventilator with Compressor)
    parent_equipment_id = fields.Many2one('maintenance.equipment', 'Parent Asset')
    child_equipment_ids = fields.One2many('maintenance.equipment', 'parent_equipment_id', 'Sub-Assets/Child Assets')

    # Accessories, Probes, Attachments
    accessory_ids = fields.One2many('asset.accessory', 'equipment_id', 'Accessories')
    probe_ids = fields.One2many('asset.probe', 'equipment_id', 'Probes/Attachments')

    # PMS (Preventive Maintenance Schedule)
    pms_frequency = fields.Integer('PMS Frequency (Days)')
    pms_checklist_template_id = fields.Many2one('asset.checklist.template', 'PMS Checklist')

    # Calibration (for IMD/IMTE Equipment)
    last_calibration_date = fields.Date('Last Calibration')
    next_calibration_date = fields.Date('Next Calibration Due')
    calibration_frequency = fields.Integer('Calibration Frequency (Days)')
    calibration_agency = fields.Char('Calibration Agency (External)')
    calibration_certificate = fields.Binary('Calibration Certificate')
    calibration_certificate_no = fields.Char('Certificate Number')

    # Statutory Compliance (AERB/PNDT/Blood Bank)
    statutory_type = fields.Selection([
        ('aerb', 'AERB (Radiology - X-Ray, CT, etc.)'),
        ('pndt', 'PNDT (Ultrasound/Echo)'),
        ('blood_bank', 'Blood Bank License'),
        ('none', 'None'),
    ])
    statutory_license_no = fields.Char('License/Registration Number')
    statutory_expiry_date = fields.Date('License Expiry Date')
    statutory_renewal_date = fields.Date('Next Renewal Due')
    statutory_document = fields.Binary('License Document')
    # AERB specific
    aerb_procurement_license = fields.Char('AERB Procurement License')
    aerb_site_approval = fields.Boolean('Site Drawing Approved')
    aerb_qa_report_date = fields.Date('Last QA Report Date')  # Every 2 years

    # Condemnation
    is_condemned = fields.Boolean('Condemned')
    condemnation_id = fields.Many2one('asset.condemnation')
    condemnation_date = fields.Date()

    # Asset Life (8 years typical for hospital equipment)
    expected_life_years = fields.Integer('Expected Life (Years)', default=8)
    end_of_life_date = fields.Date('End of Life Date', compute='_compute_end_of_life')

    # User Assignment
    assigned_user_id = fields.Many2one('res.users', 'Assigned To (User)')
    assigned_technician_id = fields.Many2one('res.users', 'BME Technician')
```

---

## Part 4: Implementation Phases

### Phase 1: Core Migration (Weeks 1-2)
1. Create new module structure for Odoo 19
2. Update Python code for Odoo 19 API compatibility
3. Migrate OWL 2 widget to OWL 3
4. Update all XML views for Odoo 19 syntax
5. Test base functionality (equipment, work orders, stages)

### Phase 2: Contract Management (Weeks 3-4)
1. Implement `asset.contract` model
2. Create contract views and workflows
3. Add contract status to equipment
4. Implement contract expiry alerts (CRON)
5. Link work orders to contracts

### Phase 3: Handing Over & Condemnation (Weeks 5-6)
1. Implement `asset.handover` model with approval workflow
2. Implement `asset.condemnation` model with committee approvals
3. Create PDF reports for both
4. Link to work orders and equipment history

### Phase 4: Gate Pass & Incident (Weeks 7-8)
1. Implement `asset.gate.pass` with security workflow
2. Implement `asset.incident` with Quality department integration
3. Create notification templates
4. Link to work orders and equipment history

### Phase 5: Loan & Stores (Weeks 9-10)
1. Implement `asset.loan` for internal transfers
2. Implement `asset.stores` for BME inventory
3. Create stock tracking and reorder alerts

### Phase 6: Enhanced Equipment & Calibration (Weeks 11-12)
1. Add all extended equipment fields
2. Implement sub-asset hierarchy
3. Implement calibration tracking with alerts
4. Implement statutory compliance tracking

### Phase 7: Notifications & Reports (Weeks 13-14)
1. Configure SMS gateway integration
2. Create all required PDF reports
3. Implement dashboard enhancements
4. Add new analysis views

### Phase 8: Testing & Deployment (Weeks 15-16)
1. Unit testing all models
2. Integration testing workflows
3. User acceptance testing
4. Data migration from existing system
5. Production deployment

---

## Part 5: Data Migration Strategy

### 5.1 Equipment Migration
```sql
-- Equipment data from existing mm_maintenance
INSERT INTO aitc_asset_equipment (id, name, location, ...)
SELECT id, name, location, ...
FROM maintenance_equipment;
```

### 5.2 Work Order Migration
- Map existing maintenance.request records
- Preserve all history and chatter
- Map stage transitions

### 5.3 New Field Population
- Contract status: Set based on equipment type and configuration
- Warranty dates: Manual entry or import from vendor data
- Purchase details: Import from accounting system if available

---

## Part 6: Security Model

### 6.1 Security Groups (Hospital Roles)

| Group | Access Level | Hospital Role |
|-------|-------------|---------------|
| BME Basic User | Read equipment, create work orders | End Users, Nurses, Technicians |
| BME Engineer | Process work orders, view contracts | BME Engineers/Technicians |
| BME Manager | Full CRUD on maintenance modules | BME Manager, GM |
| Department HOD | Approve handovers, view dept assets | Department HODs, Intensivists |
| Contract Manager | Manage AMC/CMC contracts and renewals | Admin, Finance |
| Condemnation Committee | Approve condemnations | Management, Admin, BME |
| Gate Pass Security | Check-in/out gate passes | Security Personnel |
| Quality Manager | Manage incidents, investigations | Quality Department |
| Nursing Superintendent | View/acknowledge handovers | Nursing Leadership |
| Hospital Admin | Full system access | Hospital Administration |

### 6.2 Record Rules
- Equipment access based on branch/department assignment
- Work orders filtered by maintenance type (Equipment/Tool/IMD/Building/IT)
- Contracts visible to BME managers and assigned equipment users
- Incidents visible to Quality department and concerned BME staff
- Gate passes visible to Security, BME, and Admin

---

## Part 7: Integration Points

### 7.1 HIMS (Hospital Information Management System) Integration
- API endpoint for equipment lookup by department
- Work order creation from HIMS interface
- Asset status synchronization (available/under repair/condemned)
- Central Pharmacy to BME Sub-stores transfer integration

### 7.2 Central Pharmacy Integration
- CAPEX equipment delivery tracking from Central Pharmacy to BME Sub-stores
- PO-based asset receipt and registration
- Accessories and spares delivery against BME indent

### 7.3 Accounting/Finance Integration
- Contract billing automation (quarterly/half-yearly/annually)
- Asset depreciation sync
- Condemnation financial write-off
- Bill submission workflow to Accounts department

### 7.4 SMS Gateway (SMS Country)
- Work order creation notification to BME Engineer
- Escalation alerts to BME Manager/GM for critical equipment (24hr+ pending)
- Contract expiry reminders (2 months before)
- Statutory license renewal alerts
- Handover acknowledgement notifications to End Users/HODs

### 7.5 Email Notifications
- Work order lifecycle (Created → Assigned → Resolved → Closed)
- Critical equipment breakdown alerts to Management
- PM schedule reminders
- Calibration due alerts for IMD equipment

---

## Part 8: Deliverables

1. **Module Package**: `aitc_hospital_asset_management` Odoo 19 Community module
2. **User Documentation**: Complete user guide for BME staff, End Users, Management
3. **Technical Documentation**: Developer guide and API documentation
4. **Migration Scripts**: Data migration tools from existing mm_maintenance
5. **Test Cases**: Unit and integration tests for all workflows
6. **Training Materials**: Role-based training decks (BME, End Users, Management, Security)
7. **PDF Report Templates**: Work Order, Handing Over Form, Gate Pass, Condemnation Form

---

## Appendix A: FRS to Model Mapping

| FRS Requirement | Model | Status |
|-----------------|-------|--------|
| Asset Registration (CAPEX) | maintenance.equipment (extended) | Enhancement |
| Asset Lists (AMC/CMC/BME/Warranty/Rental/Condemned) | asset.contract + equipment filters | New |
| Handing Over Form (with acknowledgements) | asset.handover | New |
| Work Order Management (BME Tickets) | maintenance.request (existing) | Available |
| Breakdown Management | maintenance.request (existing) | Available |
| PM Scheduling (Preventive Maintenance) | maintenance.request + CRON | Available |
| Calibration (IMD/IMTE) | maintenance.equipment + request | Enhancement |
| Condemnation (Committee Approval) | asset.condemnation | New |
| Incident Reporting (Quality Dept) | asset.incident | New |
| Gate Pass (Returnable/Non-returnable) | asset.gate.pass | New |
| Internal Loan (Dept to Dept/BME Standby) | asset.loan | New |
| BME Sub-stores (Spares/Accessories) | asset.bme.stores | New |
| Contract Management (AMC/CMC Lifecycle) | asset.contract | New |
| Dashboard (BME KPIs) | maintenance.dashboard.tile (enhanced) | Enhancement |
| Notifications (Email/SMS) | mail.thread + SMS gateway | Enhancement |
| Mobile App | PWA / Responsive Web | Available |
| Statutory Compliance (AERB/PNDT/Blood Bank) | maintenance.equipment fields | New |

---

## Appendix B: Technical Specifications

### Database Size Estimates (Hospital Context)
- Medical Equipment: 3,000-5,000 records (across branches)
- Work Orders/Tickets: 50,000+ records (projected 3 years, ~800/month)
- Contracts (AMC/CMC): 500-1,000 records
- Handing Over Forms: 500+/year (new CAPEX installations)
- Gate Passes: 3,000-5,000/year
- Incidents: 200-500/year
- Internal Loans: 500-1,000/year

### Performance Considerations
- Index critical search fields (equipment_id, department_id, contract_status)
- Optimize SQL views for large datasets (MTBF/MTTR analytics)
- Implement pagination for list views
- Cache dashboard KPI computations
- Scheduled CRON jobs for PM alerts, contract expiry, calibration due

### Hospital-Specific Considerations
- Multi-branch/center support
- Department-wise access control
- Critical equipment priority handling (ICU, OT, Emergency)
- 24/7 escalation workflows for life-support equipment
- Integration readiness for HIMS/Central Pharmacy

---

## Appendix C: Hospital Master Data Models

| Model | Description | Examples |
|-------|-------------|----------|
| hospital.branch | Hospital branches/centers | Main Hospital, Branch A, Satellite Clinic |
| hospital.block | Building blocks | Block A, Block B, Annexe |
| hospital.floor | Floor levels | Ground Floor, 1st Floor, Basement |
| hospital.department | Clinical/Admin departments | ICU, OT, Radiology, Cardiology, BME |
| hospital.ward | Wards/Units within departments | ICU Ward 1, NICU, General Ward |

---

*Document Version: 1.1*
*Created: March 2026*
*Updated: Hospital Terminology*
*Author: Arsenal ITC*
