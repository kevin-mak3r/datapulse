# Revisión de seguridad de la demo local

La demo ejecuta una API y dos procesos de fondo con un volumen PostgreSQL propio y un volumen Redis propio. Sus cuatro puertos publicados se enlazan a 127.0.0.1. El script comprueba los puertos, volúmenes y orígenes resueltos antes de arrancar y cargar datos. Las contraseñas se generan para la demo y permanecen en un archivo local fuera de Git.

La web añade protección contra incrustación y MIME sniffing, limita el envío de referencias y deshabilita cámara, micrófono y geolocalización. La API exige sesión para consultar datos comerciales y limita las operaciones por rol y organización. El inicio de sesión local usa HTTP en loopback. La preparación de datos genera ventas ficticias.

Antes de exponer una instancia real, hay que configurar HTTPS, limitar el registro y la carga de archivos, definir retención y cuotas, revisar aislamiento en PostgreSQL y escanear de nuevo las imágenes. La demo admite acciones de administración sobre las muestras. La configuración local permite recorrer estos flujos durante una entrevista.
