"""Endpoints whitelisted para crear/firmar y timbrar CFDIs."""

from __future__ import annotations

import frappe
from frappe import _

from erpnext_mexico_compliance.controllers.common import CFDIStatus
from erpnext_paclibre.pac.client import CertificaCFDIClient
from erpnext_paclibre.pac.errors import PacError, parse_pac_response


def get_settings():
    return frappe.get_cached_doc("Paclibre PAC Settings")


def get_client(settings=None) -> CertificaCFDIClient:
    settings = settings or get_settings()
    return CertificaCFDIClient(
        username=settings.username,
        password=settings.get_password("password"),
    )


@frappe.whitelist()
def get_company_csds(company: str):
    """CSDs enlazados a la compañía (el doctype NO tiene campo disabled)."""
    return frappe.get_all(
        "Digital Signing Certificate",
        filters={"company": company},
        fields=["name"],
        order_by="creation desc",
    )


def _validate_csd(csd_name: str, company: str):
    if not csd_name:
        frappe.throw(
            _("No hay un Digital Signing Certificate para la compañía {0}.").format(company)
        )
    csd_company = frappe.get_value("Digital Signing Certificate", csd_name, "company")
    if csd_company != company:
        frappe.throw(
            _("El certificado {0} pertenece a la compañía {1}, no a {2}.").format(
                csd_name, csd_company, company
            )
        )
    return csd_name


def _require_validated_invoice(name: str):
    invoice = frappe.get_doc("Sales Invoice", name)
    if invoice.docstatus != 1:
        frappe.throw(_("La factura debe estar validada (Submitted) antes de generar el CFDI."))
    # Timbrada si cualquiera de los dos mundos ya guardó XML timbrado
    if invoice.paclibre_stamped_xml or invoice.mx_stamped_xml:
        frappe.throw(
            _("Esta factura ya fue timbrada (UUID {0}).").format(
                invoice.mx_uuid or invoice.paclibre_uuid or ""
            )
        )
    return invoice


def build_signed_xml(invoice, certificate: str) -> bytes:
    """Firma delegando en el método whitelisted de erpnext_mexico_compliance.

    invoice.sign_cfdi hace: get_cfdi_voucher(csd) → voucher.sign(csd.signer)
    → voucher.process(True), con TODAS sus validaciones de SAT.
    """
    cfdi = invoice.sign_cfdi(certificate)
    return cfdi.xml_bytes()


@frappe.whitelist()
def create_and_sign_cfdi(name: str, certificate: str | None = None):
    """BOTÓN 1: crea y firma el XML (sin timbrar) con el CSD del diálogo."""
    invoice = _require_validated_invoice(name)
    certificate = _validate_csd(certificate, invoice.company)

    xml = build_signed_xml(invoice, certificate)
    invoice.db_set("paclibre_signed_xml", xml.decode("utf-8"))

    frappe.msgprint(
        _("XML del CFDI generado y firmado con {0}. Ya puedes timbrarlo.").format(certificate)
    )
    return {"ok": True, "csd": certificate}


@frappe.whitelist()
def stamp_cfdi(name: str, certificate: str | None = None):
    """BOTÓN 2: timbra con el PAC configurado.

    Replica el flujo de stamp_cfdi de compliance (run_method hooks)
    pero enviando al PAC elegido en Paclibre PAC Settings en vez del
    web service de TI-Sin-Problemas.
    """
    invoice = _require_validated_invoice(name)

    settings = get_settings()
    if not settings.username:
        frappe.throw(_("Configura Usuario y Contraseña en Paclibre PAC Settings."))

    # Usa el XML firmado del botón 1; si no existe, firma al vuelo
    if invoice.paclibre_signed_xml:
        xml = invoice.paclibre_signed_xml.encode("utf-8")
    else:
        certificate = _validate_csd(certificate, invoice.company)
        xml = build_signed_xml(invoice, certificate)

    client = get_client(settings)

    # Hooks de la otra app (mismo mecanismo que su stamp_cfdi)
    invoice.run_method("before_stamp_cfdi")

    try:
        # Confirmado en manual p. 8-9: getCFDi (prod) / getCFDiTest (pruebas),
        # mismos parámetros psUsuario/psPassword/pyXML, mismo endpoint.
        stamped = client.get_cfdi_test(xml) if settings.test_mode else client.get_cfdi(xml)
        tfd, _root = parse_pac_response(stamped)
    except PacError as exc:
        frappe.throw(_("El PAC rechazó el comprobante: {0}").format(str(exc)))

    uuid_val = tfd.get("UUID")

    # --- Campos REALES de erpnext_mexico_compliance (fieldnames verificados) ---
    invoice.db_set("mx_stamped_xml", stamped.decode("utf-8"))
    invoice.db_set("mx_uuid", uuid_val)
    invoice.db_set("mx_cfdi_status", CFDIStatus.VALID.value)

    # --- Campos propios de Paclibre ---
    invoice.db_set("paclibre_stamped_xml", stamped.decode("utf-8"))
    invoice.db_set("paclibre_uuid", uuid_val)
    invoice.db_set("paclibre_stamped_on", frappe.utils.now())

    # Hook post-estampado de la otra app
    invoice.run_method("after_stamp_cfdi")

    frappe.msgprint(
        _("CFDI Stamped Successfully. UUID: {0}").format(uuid_val),
        indicator="green",
        alert=True,
    )
    return {"uuid": uuid_val, "xml": stamped.decode("utf-8")}


@frappe.whitelist()
def test_connection():
    """Prueba de conexión desde Paclibre PAC Settings (getFecha)."""
    settings = get_settings()
    client = get_client(settings)
    fecha = client.get_fecha()
    frappe.msgprint(_("Conexión exitosa. Fecha del servidor PAC: {0}").format(fecha))
    return {"fecha": fecha}
