app_name = "erpnext_paclibre"
app_title = "Erpnext Paclibre"
app_publisher = "restauranteycafe"
app_email = "alan@restauranteycafe.com"
app_description = "CFDI stamping via alternative PACs (CertificaCFDI) for ERPNext Mexico"
app_license = "mit"

required_apps = ["erpnext", "erpnext_mexico_compliance"]

after_install = "erpnext_paclibre.setup.install.after_install"

doctype_js = {
    "Sales Invoice": "public/js/sales_invoice.js",
    "Paclibre PAC Settings": "public/js/paclibre_pac_settings.js",
}
