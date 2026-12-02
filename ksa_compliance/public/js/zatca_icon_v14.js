// frappe 14 has no `app_include_icons` hook: www/app.py reads only
// `app_include_js` and `app_include_css`, and app.html inlines frappe's own
// sprite alone. The `#icon-zatca` symbol therefore never reaches the DOM, and
// the ZATCA workspace icon renders blank. Fetch the sprite and add it here.
//
// The symbols are appended to frappe's own `#frappe-symbols` element rather
// than to a separate <svg>: the Icon field control lists
// `$("#frappe-symbols > symbol[id]")` (frappe/public/js/frappe/form/controls/icon.js),
// so a symbol anywhere else would render but never be offered in the picker.
//
// v15+ register the sprite through `app_include_icons` and never load this file.
(() => {
	const SPRITE_URL = "/assets/ksa_compliance/icons/zatca.svg";
	const HOST_ID = "frappe-symbols";
	const XLINK_NS = "http://www.w3.org/1999/xlink";

	function add_symbols(markup) {
		const host = document.getElementById(HOST_ID);
		if (!host) {
			// app.html always inlines frappe's sprite, so this means the desk markup
			// changed and the icon will stay blank — say so rather than fail mute.
			console.error(
				`ksa_compliance: no #${HOST_ID} element, cannot add the ZATCA icon`
			);
			return;
		}

		const parsed = new DOMParser().parseFromString(markup, "image/svg+xml");
		const added = [];

		parsed.querySelectorAll("symbol[id]").forEach((symbol) => {
			if (document.getElementById(symbol.id)) return; // already present
			host.appendChild(document.importNode(symbol, true));
			added.push(symbol.id);
		});

		if (!added.length) return;

		// resolve_pending_uses() uses CSS namespace selector syntax; isolate it so a
		// problem there can never be reported as the sprite failing to load, since
		// by this point the symbols are already in the DOM.
		try {
			resolve_pending_uses(added);
		} catch (error) {
			console.error("ksa_compliance: could not refresh pending ZATCA icons", error);
		}
	}

	// A <use> rendered before its symbol existed keeps an empty shadow tree, so
	// re-assign its href to make the browser resolve the reference again. Clearing
	// it first matters: setting the same value back can be treated as a no-op.
	//
	// v14's own frappe.utils.icon writes a plain `href`, but older templates and
	// third-party markup may still use `xlink:href`, so match either namespace and
	// rewrite whichever attribute the element actually carries.
	function resolve_pending_uses(ids) {
		ids.forEach((id) => {
			const target = `#${id}`;
			document
				.querySelectorAll(`use[href="${target}"], use[*|href="${target}"]`)
				.forEach((use) => {
					if (use.hasAttribute("href")) {
						use.setAttribute("href", "");
						use.setAttribute("href", target);
					} else {
						use.setAttributeNS(XLINK_NS, "xlink:href", "");
						use.setAttributeNS(XLINK_NS, "xlink:href", target);
					}
				});
		});
	}

	function load() {
		fetch(SPRITE_URL)
			.then((response) => {
				if (!response.ok) throw new Error(`HTTP ${response.status}`);
				return response.text();
			})
			.then(add_symbols)
			.catch((error) =>
				console.error("ksa_compliance: could not load the ZATCA icon sprite", error)
			);
	}

	// app.html inlines the sprite at the top of <body>, before these scripts, so
	// the host element is normally already there.
	if (document.getElementById(HOST_ID)) {
		load();
	} else {
		document.addEventListener("DOMContentLoaded", load);
	}
})();
