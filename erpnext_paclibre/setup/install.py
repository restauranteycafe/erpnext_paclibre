"""Post-install: crea los custom fields de Paclibre en Sales Invoice."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def after_install():
    create_custom_fields(
        {
            "Sales Invoice": [
                dict(
                    fieldname="paclibre_section",
                    fieldtype="Section Break",
                    label="PAC Libre",
                    insert_after="cancellation_acknowledgement",
                    collapsible=1,
                ),
                # CAMPO PROPIO para el XML firmado SIN timbrar (botón 1)
                dict(
                    fieldname="paclibre_signed_xml",
                    fieldtype="Code",
                    label="CFDI XML Firmado (Paclibre)",
                    options="XML",
                    read_only=1,
                    insert_after="paclibre_section",
                    no_copy=1,
                    allow_on_submit=1,
                ),
                dict(
                    fieldname="paclibre_stamped_xml",
                    fieldtype="Code",
                    label="CFDI XML Timbrado (Paclibre)",
                    options="XML",
                    read_only=1,
                    insert_after="paclibre_signed_xml",
                    no_copy=1,
                    allow_on_submit=1,
                ),
                dict(
                    fieldname="paclibre_cb",
                    fieldtype="Column Break",
                    insert_after="paclibre_stamped_xml",
                ),
                dict(
                    fieldname="paclibre_uuid",
                    fieldtype="Data",
                    label="UUID Folio Fiscal (Paclibre)",
                    read_only=1,
                    insert_after="paclibre_cb",
                    no_copy=1,
                    allow_on_submit=1,
                ),
                dict(
                    fieldname="paclibre_stamped_on",
                    fieldtype="Datetime",
                    label="Timbrado el (Paclibre)",
                    read_only=1,
                    insert_after="paclibre_uuid",
                    no_copy=1,
                ),
            ]
        }
    )
