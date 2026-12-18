frappe.ui.form.on("Paclibre PAC Settings", {
  refresh(frm) {
    frm.add_custom_button(__("Probar conexión"), () => {
      frappe.call({
        method: "erpnext_paclibre.api.test_connection",
        freeze: true,
        freeze_message: __("Contactando al PAC..."),
      });
    });
  },
});
