# -*- coding: utf-8 -*-
{
    'name': 'Hospital Asset Management',
    'version': '19.0.1.0',
    'category': 'Maintenance',
    'summary': 'Hospital BME Asset Management with Contracts, Handover, Condemnation & Gate Pass',
    'description': """
Hospital Asset Management System
================================

Comprehensive asset management system for Hospital Biomedical Engineering (BME) departments.

Features:
---------
* Medical Equipment Management (Diagnostic, Therapeutic, Life Support, etc.)
* Hospital Location Hierarchy (Branch → Block → Floor → Department → Ward)
* Work Order Management with 7-stage workflow
* Contract Management (AMC/CMC/Warranty/Rental)
* Asset Handing Over Form with multi-level acknowledgement
* Condemnation Workflow with committee approvals
* Gate Pass for external repairs (Returnable/Non-returnable)
* Incident Reporting with Quality department integration
* Internal Loan (Department to Department / BME Standby)
* Preventive Maintenance (PM) Scheduling
* Calibration Tracking for IMD/IMTE equipment
* Statutory Compliance (AERB/PNDT/Blood Bank)
* Dashboard with KPIs (MTBF/MTTR analytics)
* QR/Barcode Scanner for equipment lookup
* Email & SMS Notifications

Target Users:
-------------
* BME Department (Engineers, Managers, GM)
* Department HODs & Nursing Superintendents
* Quality Department
* Security Personnel
* Hospital Administration

Based on mm_maintenance module, upgraded for Odoo 19 Community.
    """,
    'author': 'Arsenal ITC',
    'website': 'https://arsenalitc.com',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',
        'maintenance',
    ],
    'data': [
        # Security - Groups first
        'security/security_groups.xml',
        'security/ir.model.access.csv',
        'security/record_rules.xml',
        # Data
        'data/sequences.xml',
        'data/mail_templates.xml',
        # Views - Masters
        'views/hospital_master_views.xml',
        # Views - Equipment
        'views/equipment_views.xml',
        # Views - Transactions
        'views/maintenance_request_views.xml',
        'views/contract_views.xml',
        'views/handover_views.xml',
        'views/condemnation_views.xml',
        'views/gate_pass_views.xml',
        'views/incident_views.xml',
        'views/loan_views.xml',
        # Views - Dashboard & Analysis
        'views/dashboard_views.xml',
        # Views - Menu
        'views/menu_views.xml',
        # Wizards
        'wizard/cancel_reason_wizard_views.xml',
        # Reports
        'report/work_order_report.xml',
        'report/handover_report.xml',
        'report/gate_pass_report.xml',
        'report/condemnation_report.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'aitc_hospital_asset_management/static/src/css/dashboard.css',
            'aitc_hospital_asset_management/static/src/css/qr_scan.css',
            'aitc_hospital_asset_management/static/src/js/qr_scanner_widget.js',
        ],
    },
    'demo': [],
    'installable': True,
    'auto_install': False,
    'application': True,
}
