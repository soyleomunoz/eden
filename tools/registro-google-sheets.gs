/**
 * Registro interno de Camping El Edén (campingeleden.cl)
 * Pegar en: Google Sheets → Extensiones → Apps Script. Instrucciones en tools/REGISTRO.md
 *
 * Crea y llena dos hojas en la planilla:
 *   - "WhatsApp extranjeros"     → clics en WhatsApp y envíos del formulario de visitantes extranjeros
 *   - "Clics pasarela de pago"   → clics en botones de pago
 */

// Debe ser igual a REGISTRO_CLAVE en index.html
var CLAVE = "eden-registro-2026";
var ZONA = "America/Santiago";

var HOJAS = {
  whatsapp: {
    nombre: "WhatsApp extranjeros",
    columnas: [
      ["Fecha (Chile)", "_fecha"], ["Tipo", "tipo"], ["Nombre", "nombre"], ["Teléfono", "telefono"],
      ["Plan", "plan"], ["Fecha visita", "fecha_visita"], ["Personas", "personas"], ["Comentario", "comentario"],
      ["Procedencia", "procedencia"], ["Idioma", "idioma"], ["Sección / botón", "seccion"], ["WhatsApp destino", "destino"],
      ["ID visitante", "visitante"], ["Página", "pagina"], ["Llegó desde", "referencia"],
      ["utm_source", "utm_source"], ["utm_campaign", "utm_campaign"], ["Dispositivo", "dispositivo"]
    ]
  },
  pago: {
    nombre: "Clics pasarela de pago",
    columnas: [
      ["Fecha (Chile)", "_fecha"], ["Canal", "canal"], ["Pasarela", "pasarela"], ["Producto", "producto"],
      ["Precio mostrado", "precio"], ["Moneda", "moneda"], ["Nombre (formulario)", "nombre"], ["Teléfono (formulario)", "telefono"],
      ["Procedencia", "procedencia"], ["Idioma", "idioma"], ["Botón", "boton"], ["Sección", "seccion"],
      ["ID visitante", "visitante"], ["Página", "pagina"], ["Llegó desde", "referencia"],
      ["utm_source", "utm_source"], ["utm_campaign", "utm_campaign"], ["Dispositivo", "dispositivo"], ["Enlace", "enlace"]
    ]
  }
};

function doPost(e) {
  var d;
  try { d = JSON.parse(e.postData.contents); } catch (err) { return salida("json"); }
  if (!d || d.clave !== CLAVE || !HOJAS[d.hoja]) return salida("rechazado");

  var conf = HOJAS[d.hoja];
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    var hoja = obtenerHoja(conf);
    var fila = conf.columnas.map(function (c) {
      if (c[1] === "_fecha") return Utilities.formatDate(new Date(), ZONA, "yyyy-MM-dd HH:mm:ss");
      return limpiar(d[c[1]]);
    });
    hoja.appendRow(fila);
  } finally {
    lock.releaseLock();
  }
  return salida("ok");
}

// Para probar que la aplicación web responde (abrir la URL /exec en el navegador)
function doGet() { return salida("Registro Camping El Edén activo"); }

function obtenerHoja(conf) {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var hoja = ss.getSheetByName(conf.nombre);
  if (!hoja) {
    hoja = ss.insertSheet(conf.nombre);
    hoja.appendRow(conf.columnas.map(function (c) { return c[0]; }));
    hoja.getRange(1, 1, 1, conf.columnas.length).setFontWeight("bold").setBackground("#1F4D3A").setFontColor("#ffffff");
    hoja.setFrozenRows(1);
  }
  return hoja;
}

// Texto plano, largo acotado y sin fórmulas (evita que alguien inyecte =FÓRMULAS en la planilla)
function limpiar(v) {
  if (v === undefined || v === null) return "";
  var s = String(v).replace(/[\r\n\t]+/g, " ").trim().slice(0, 500);
  if (/^[=+\-@]/.test(s)) s = "'" + s;
  return s;
}

function salida(t) { return ContentService.createTextOutput(t).setMimeType(ContentService.MimeType.TEXT); }

// Ejecútala una vez desde el editor para crear las dos hojas con sus encabezados
function crearHojas() { obtenerHoja(HOJAS.whatsapp); obtenerHoja(HOJAS.pago); }
