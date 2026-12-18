# Codex Resource Optimizer

**Decide cuándo aprovechar tu plan, trabajar en tu equipo o usar créditos de la API de OpenAI.**

[English](README.en.md) · [Descargar v1.0.0](https://github.com/takove/codex-resource-optimizer/releases/download/v1.0.0/codex-resource-optimizer.zip) · [Licencia MIT](LICENSE)

Esta skill para Codex compara opciones según el resultado que necesitas, la privacidad, el tiempo y el coste adicional. Puedes empezar sin clave, sin configurar un presupuesto y sin tener créditos de API.

> Tengo 100 videos para subtitular y no sé cuánto duran. ¿Qué puedo resolver con mi plan? ¿Cuánto costaría automatizarlo?

Codex debería pedir la duración o medirla localmente con permiso, comprobar qué herramientas tienes y proponer una prueba pequeña. Si faltan datos, debe explicar qué falta para calcular el coste. El número de videos por sí solo no basta.

## Pruébala en un minuto

**Con el ZIP** · Extrae la carpeta `codex-resource-optimizer` dentro de `.agents/skills` en tu carpeta de usuario. Comprueba que el archivo quede en `~/.agents/skills/codex-resource-optimizer/SKILL.md`. En Windows la carpeta de usuario es `%USERPROFILE%`. Conserva cualquier instalación previa antes de actualizar.

**Con Git** · Elige una sola forma de instalación. En macOS o Linux ejecuta en la terminal y en Windows usa PowerShell.

```sh
git clone --depth 1 --branch v1.0.0 https://github.com/takove/codex-resource-optimizer.git "$HOME/.agents/skills/codex-resource-optimizer"
```

Abre una sesión de Codex. Si la skill no aparece, reinicia Codex. [Ubicaciones que admite Codex](https://learn.chatgpt.com/docs/build-skills).

```text
$codex-resource-optimizer Compara mi plan, una solución local y la API
para subtitular 100 videos. Explícame qué datos faltan para estimar
el coste y cómo comprobar la calidad. No subas archivos ni gastes créditos.
```

También puedes probar estos encargos en modo asesor.

- «Mi app necesita clasificar tickets. Diseña una prueba con datos ficticios y dime qué parte necesita el modelo real».
- «Tengo créditos que vencen pronto. Revisa solo estos dos proyectos y recomienda gasto cero si el plan ya cubre el trabajo».

## Elige quién autoriza cada operación

| Modo | Qué hace Codex | Permiso de gasto |
|---|---|---|
| **Advisor** · predeterminado | Compara opciones y estima costes | Ninguno |
| **Assisted** | Reserva el máximo estimado antes de usar una integración autorizada | Confirmación para cada solicitud |
| **Autonomous** | Puede ejecutar una tarea ya solicitada mediante esa integración | Autorización previa con alcance, importe y vencimiento definidos |

Para configurar la skill, escribe `$codex-resource-optimizer ayúdame a configurar mi perfil en modo asesor`. Para cambiar de modo, indica los proyectos y operaciones permitidos, datos autorizados, fondo utilizable, límites y fecha final. La instalación no concede permisos ni programa tareas. Si ya usas otro control de gasto obligatorio, mantén esta skill en Advisor.

## Demostración sin conexión

La comparación básica funciona mediante instrucciones. Para el registro y la calculadora usa Python 3.11 o posterior, sin paquetes adicionales. Desde la carpeta de la skill ejecuta lo siguiente. En Windows puedes sustituir `python3` por `py -3`.

```sh
python3 -B scripts/optimizer.py demo
python3 -B scripts/optimizer.py estimate 30000 2 --per 1000000
```

La demo utiliza US$10 ficticios y deja US$1 de margen. Al reservar US$2 quedan US$7 disponibles. Al confirmar un gasto de US$0,40 quedan US$8,60. El segundo comando estima US$0,06 con una tarifa inventada de US$2 por millón de unidades. Ninguno de los dos comandos toca tu registro o usa la red.

## Qué controla y qué queda fuera

- **Presupuesto**. El registro local usa SQLite fuera de la skill. Puedes coordinar equipos mediante un repositorio privado dedicado y GitHub CLI. No utilices este repositorio público para guardar saldos.
- **Verificación**. La sesión o el usuario comprueba el panel, la cobertura y las tarifas. El programa no obtiene el saldo directamente de OpenAI. Una lectura permite reservas durante cinco minutos como máximo. La autorización acumulada no aumenta con una renovación.
- **Ejecución**. La herramienta de presupuesto no envía solicitudes a OpenAI ni guarda claves. Codex necesita una integración ya autorizada para ejecutar una operación real. Si falta una comprobación o hay dudas sobre un cargo, debe detenerse y mantener la reserva.
- **Protección**. El registro coordina las sesiones que lo usan. No bloquea cargos del proveedor, consumo externo o errores de estimación. Nunca compartas claves, registros ni capturas de facturación en incidencias públicas.

[Protocolo y comandos](references/budget.md) · [Ejemplos y fuentes](references/routes.md) · [Seguimiento opcional](references/monitoring.md) · [Instrucciones de la skill](SKILL.md)

Para verificar el código localmente ejecuta `python3 -B -m unittest discover -s tests -v`. Las pruebas usan datos sintéticos y simulan GitHub.

Proyecto comunitario independiente. No está afiliado a OpenAI.
