# Registro interno: contactos por WhatsApp y clics de pago

El sitio está en GitHub Pages (sin servidor), así que el registro se guarda en una **planilla privada de Google Sheets** que solo tú ves, a través de un script de Apps Script.

Qué se registra:

| Hoja | Cuándo | Datos |
|---|---|---|
| **Contactos WhatsApp** | Cualquier visitante (chileno o extranjero) toca un botón de WhatsApp o envía el formulario. La columna **Procedencia** dice si es Chileno, Extranjero o Sin indicar (por ejemplo, alguien en el sitio en inglés que no marcó nada). | Fecha, tipo (Botón/Formulario), procedencia, nombre, teléfono, plan, fecha de visita, personas, comentario (solo si usó el formulario), idioma, sección, número de destino, de dónde llegó, UTM, dispositivo |
| **Clics pasarela de pago** | Cualquiera hace clic en un botón de pago (`data-pago`), chileno o extranjero. | Fecha, canal, pasarela, producto, precio mostrado, moneda, nombre y teléfono si llenó el formulario, idioma, de dónde llegó, UTM, enlace |

Cada fila trae un **ID visitante** (guardado en el navegador), para cruzar quién escribió por WhatsApp y después hizo clic en pagar.

> Ojo: se registra la *intención* (el clic que abre WhatsApp o la pasarela). No se puede saber desde el sitio si la persona finalmente envió el mensaje o completó el pago.

## Activarlo (una sola vez, ~5 minutos)

1. Crea una planilla nueva en Google Sheets, por ejemplo "Registro Camping El Edén".
2. En la planilla: **Extensiones → Apps Script**. Borra lo que aparece y pega todo el contenido de `tools/registro-google-sheets.gs`. Guarda.
3. (Opcional) En el editor elige la función `crearHojas` y presiona **Ejecutar**. Acepta los permisos. Se crean las dos hojas con encabezados (si no, se crean solas con el primer registro).
4. **Implementar → Nueva implementación** → tipo **Aplicación web**:
   - Ejecutar como: **Yo**
   - Quién tiene acceso: **Cualquier usuario** (necesario para que el sitio pueda escribir; la planilla sigue siendo privada)
5. Copia la **URL de la aplicación web** (termina en `/exec`).
6. En `index.html`, sección CONFIGURACIÓN, pega la URL:
   ```js
   var REGISTRO_URL = "https://script.google.com/macros/s/XXXX/exec";
   ```
7. Sube el cambio. Prueba: abre `https://campingeleden.cl`, toca un botón de WhatsApp y revisa la hoja.

Si cambias `CLAVE` en el script, cambia también `REGISTRO_CLAVE` en `index.html`. Si editas el script después, usa **Implementar → Administrar implementaciones → Editar → Nueva versión** para que la URL siga siendo la misma.

## Botones de pago

Cuando agregues la pasarela, basta con que el botón tenga `data-pago` (el sitio ya lo muestra solo si hay enlace en `PAGOS`). Para saber qué producto se quiso pagar, agrega `data-producto`:

```html
<a class="btn" data-pago data-producto="noche1" target="_blank" rel="noopener" hidden>Pagar</a>
```

Productos: `tinaja`, `tinaja4`, `fullday`, `fullday_comida`, `noche1`, `noche2`.

## Política de privacidad

La política de privacidad se quitó del sitio (diciembre 2026), porque la Ley 21.719 se postergó al 15 de octubre de 2027. **Si vuelves a publicarla, debe informar este registro** (planilla "Registro Camping El Edén" en Google Drive, con los contactos por WhatsApp y los clics de pago). El último texto, ya con ese aviso (secciones 3 y 7), está en el commit `6cf46db`: `git show 6cf46db:index.html`, buscar `id="politica-de-privacidad"`.
