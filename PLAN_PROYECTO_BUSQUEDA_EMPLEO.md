### Plan de proyecto: Buscador automático de ofertas de trabajo de Mantenimiento en México
#### Objetivo
Desarrollar un programa en Python que busque automáticamente ofertas de trabajo relacionadas con "Mantenimiento" en México, filtrando por criterios específicos y enviando los resultados por correo electrónico diariamente.

### Fuentes y alcance
1. Indeed Computrabajo, OCC, LinkedIn, Bumeran, Jobrapido.
2. No tengo  APIs oficiales, sería importante que acceda a internet a través de links y que un LLM que tenga acceso a busqueda de internet, usando una API KEY de GEIMINI PRO 2.5 que pueda actualizar en un archivo .env
3. De preferencia que abarque lo más posible.
### Criterios de busqueda
1. Mientras diga la palabra 'Mantenimiento' en el título o descripción, 'Facilities Manager', 'Facility Manager', 'Servicios generales', 'Utilities', 'Maintenance', 'Manager'.
2. Que esté en México, cualquier parte de la república. Remoto funciona también.
3. Cualquier tipo de empresa y titulo. Cualquier tipo de posición funciona.
4. El rango salarial es igual o mayor a 40,000 MXN mensuales (cuarenta mil pesos mexicanos mensuales). En caso de que no muestre la cantidad que la incluya.
5. No importa el tipo de contrato ni jornada.
6. No hay exclusión de palabras clave o empresas.
### Frequencia y volumen
1. Debe correr cada 24 horas a las 10:00 am hora centro méxico. 
2. Debe mostrar todos los resultados posibles que cumplan con los criterios, no se limita a un rango.
3. Ningún horario preferido para evitar bloqueos.
4. No hay problema si en algún portal se repite la oferta, que la mande igual.
### Salida y notificaciones
1. El formato de salida debe ser los links de las ofertas de trabajo en un gmail, en un correo que mande a mi cuenta de gmail.
2. El asunto del correo debe ser "Ofertas de trabajo de Mantenimiento - [Fecha actual]".
3. El cuerpo del correo debe contener los links de las ofertas de trabajo, cada link en una línea separada.
4. Si no hay ofertas nuevas, que mande un correo diciendo "No se encontraron nuevas ofertas de trabajo de Mantenimiento hoy - [Fecha actual]".
5. Puede usarse una plantilla generada para el correo.
6. El correo debe enviarse automáticamente después de cada ejecución del script E *IMPORTANTE* independetmeente de la ejecución del script A LAS 10:00 AM HORA CENTRO MÉXICO SE MANDE EL CORREO.
### Infrestrcutura
1. EL programa correrá en una laptop de forma local (pues está conectada con la api de gemini), las especificiaciones son:
    - Sistema operativo: Windows 11
    - Procesador: Intel AMD RYZEN 3 53000U with Raedon Graphics (2.60 GHz)
    - Tarjeta grafica de 2 GB
    - Memoria RAM: 8 GB (5.85 GB utilizables)
    - Espacio en disco: Cuenta con 370 GB disponibles de 477 GB.
    - Conexión a internet proveída por Telmex con una velocidad de bajada de 20 mbps y de 10 mbps de subida.
2. Estoy trabajando con un Python 3.11.9
3. Puedes generar una base de datos local de sqllite si as+i lo consideras necesario.
4. Usa las librerías que consideres más adecuadas como requests, beautifulsoup4, pandas, smtplib, sqlite3, schedule, etc.
5. Genera un sistema de logs sofisticados en el que evaluemos por medio de la temrinal el funcionamiento y debuggear errores y funciones.
### Consideraciones adicionales
1. No neceista de una politica de seguridad, auditpría o retención de datos
2. No es necesario que tenga una interfaz gráfica, puede ser un script que se ejecute en la terminal.
3. El código debe estar bien documentado y estructurado para facilitar su mantenimiento y futuras modificaciones.
4. Debe manejar excepciones y errores de manera adecuada para evitar que el script se detenga inesperadamente.
5. Basta con la generación de las notificaciones por correo electrónico, no es necesario un sistema de notificaciones adicional.
6. El idioma del código y comentarios debe ser en español.