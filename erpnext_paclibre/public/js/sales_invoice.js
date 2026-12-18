frappe.ui.form.on("Sales Invoice", {
  refresh(frm) {
    if (frm.doc.docstatus !== 1) return;

    // Diálogo de selección de CSD (mismo patrón que stampCfdi de mexico_compliance:
    // campo Link a Digital Signing Certificate filtrado por company)
    const askForCsd = (callback) => {
      frappe.prompt(
        {
          label: __("Certificado de Sellado (CSD)"),
          fieldname: "certificate",
          fieldtype: "Link",
          options: "Digital Signing Certificate",
          reqd: 1,
          filters: { company: frm.doc.company },
          get_query: () => ({
            query: "",
            filters: { company: frm.doc.company },
          }),
        },
        (values) => callback(values.certificate),
        __("Selecciona el CSD"),
        __("Continuar")
      );
    };

    const paclibreButtonsEnabled =
      !frm.doc.mx_stamped_xml && !frm.doc.paclibre_stamped_xml;

    // BOTÓN 1: crear y firmar XML
    if (paclibreButtonsEnabled) {
      frm.add_custom_button(
        __("Crear y Firmar XML"),
        () => {
          askForCsd((certificate) => {
            frappe.call({
              method: "erpnext_paclibre.api.create_and_sign_cfdi",
              args: { name: frm.doc.name, certificate },
              freeze: true,
              freeze_message: __("Generando y firmando XML..."),
            }).then(() => frm.reload_doc());
          });
        },
        __("PAC Libre")
      );
    }

    // BOTÓN 2: timbrar con el PAC
    if (paclibreButtonsEnabled) {
      frm.add_custom_button(
        __("Timbrar CFDI"),
        () => {
          askForCsd((certificate) => {
            frappe.call({
              method: "erpnext_paclibre.api.stamp_cfdi",
              args: {
                name: frm.doc.name,
                // el XML firmado guardado tiene prioridad; si no, firma con este CSD
                certificate: frm.doc.paclibre_signed_xml ? null : certificate,
              },
              freeze: true,
              freeze_message: __("Timbrando con el PAC..."),
            }).then((r) => {
              if (r.message && r.message.uuid) {
                frappe.msgprint({
                  title: __("Timbrado exitoso"),
                  indicator: "green",
                  message: __("UUID: {0}", [r.message.uuid]),
                });
              }
              frm.reload_doc();
            });
          });
        },
        __("PAC Libre")
      );
    }

    if (frm.doc.paclibre_uuid || frm.doc.mx_uuid) {
      frm.dashboard.set_headline(
        __("CFDI UUID: {0}", [frm.doc.mx_uuid || frm.doc.paclibre_uuid])
      );
    }
  },
});
