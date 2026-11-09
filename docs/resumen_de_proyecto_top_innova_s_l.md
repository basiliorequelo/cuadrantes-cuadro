# Resumen de Proyecto y Contexto Operativo: TOP INNOVA S.L.

## Objetivo del Proyecto
El objetivo principal ha sido procesar los Informes de Vida Laboral de la empresa **TOP INNOVA SOCIEDAD LIMITADA** (años 2024, 2025 y 2026) para extraer la información contractual de los trabajadores de reparto, calcular sus horas semanales y simular cuadrantes de trabajo realistas.

## Hitos Completados
1. **Extracción y Consolidación de Datos:** Se han analizado tres documentos PDF de la Tesorería General de la Seguridad Social. Se extrajeron los nombres, fechas de alta/baja y el Coeficiente a Tiempo Parcial (C.T.P.).
2. **Cálculo de Horas:** Se calcularon las horas semanales por contrato multiplicando el C.T.P. por 40 horas. Se unificaron los registros solapados o repetidos entre los distintos años.
3. **Simulación de Cuadrantes (Prueba Marzo 2026):** 
   - Se seleccionó la semana del 2 al 8 de marzo de 2026.
   - Se filtraron los trabajadores de alta en esa fecha (excluyendo perfiles de Call Center/Administración como María Isabel Mejías).
   - Se generó un cuadrante de turnos realista distribuyendo las horas en los distintos locales (TGB, Alonsi, Vilches, etc.).
   - Se aplicó una regla de negocio específica: baja carga de lunes a jueves (1 turno de día, 2-3 de noche) y alta concentración el fin de semana (viernes, sábado y domingo). 
   - Se simuló un incremento de 15 horas extra sobre la base de horas de contrato para dotar de realismo a la plantilla semanal, asegurando que ningún turno fuese inferior a 1,5 horas.

## Tabla Consolidada Histórica (2024 - 2026)
Esta tabla contiene el histórico de todos los trabajadores identificados, con sus periodos de alta y las horas semanales por contrato. Servirá como base de datos para futuras planificaciones o cálculos de costes.

| Nombre | Fecha Inicio | Fecha Fin | Horas (Contrato) |
| :--- | :--- | :--- | :--- |
| ADAN ROJAS ROMAN | 26-03-2025 | 10-08-2025 | 4 |
| ADRIAN ESCALONA VELAZQUEZ | 17-01-2024 | 28-04-2024 | 6 |
| ADRIAN MELITON RODRIGUEZ | 23-09-2026 | - | 2 |
| ALBERTO RODRIGUEZ MARQUEZ | 13-08-2025 | 05-10-2025 | 4 |
| ALBERTO RODRIGUEZ MARQUEZ (2º periodo) | 14-11-2025 | 31-12-2025 | 4 |
| ALEJANDRO MATUTE DOBLADO | 22-01-2024 | 24-03-2024 | 6 |
| ALEJANDRO ROMANO CONTRERAS | 06-10-2026 | - | 4 |
| ALEJANDRO SANCHEZ SERRANO | 07-02-2024 | 26-02-2024 | 4 |
| ALVARO LOPEZ CUEVAS | 10-09-2026 | - | 2 |
| ALVARO MENDOZA ORTIZ | 03-06-2026 | 09-08-2026 | 2 |
| ALVARO MORENO QUIÑONES | 14-10-2026 | - | 4 |
| ALVARO SANCHEZ MINGUET | 24-04-2024 | 25-08-2024 | 4 |
| ANDRES ROMANO CONTRERAS | 19-12-2023 | 04-02-2024 | 6 |
| ANDRES VEGA FERNANDEZ | 07-10-2026 | - | 4 |
| ANGEL JESUS DELGADO VALDIVIESO | 03-10-2023 | 04-01-2024 | 6 |
| ANGEL JESUS DELGADO VALDIVIESO (2º periodo) | 30-03-2024 | 20-04-2024 | 6 |
| ANGEL JESUS DELGADO VALDIVIESO (3º periodo)| 05-06-2026 | 04-10-2026 | 4 |
| ANGEL ROMERO PEÑA | 04-06-2026 | 30-08-2026 | 2 |
| ANTONIO ESCOT RODRIGUEZ | 30-10-2023 | 21-01-2024 | 6 |
| ANTONIO MANUE RUIZ MAQUEDA | 28-05-2026 | - | 4 |
| ANTONIO MATUTE GAGO | 22-04-2024 | 30-08-2024 | 4 |
| ANTONIO PEREZ PONCE | 06-12-2024 | 21-03-2025 | 4 |
| ANTONIO VARGAS GONZALEZ | 08-02-2024 | 09-04-2024 | 4 |
| BERNABE BORREGO ORTIZ | 03-12-2024 | 08-03-2026 | 4 |
| CARLOS RODRIGUEZ BOCANEGRA | 26-02-2025 | 10-06-2025 | 4 |
| CONSOLACION RIOJA VELA | 04-06-2024 | 06-06-2025 | 20 |
| CRISTIAN MUÑOZ ROMERO | 13-05-2025 | 08-09-2025 | 4 |
| DANIEL ANAYA MULERO | 07-10-2026 | - | 2 |
| DAVID DIAZ MARIN | 21-10-2024 | 25-05-2025 | 4 |
| DAVID DIAZ MARIN (2º periodo) | 01-09-2026 | 04-10-2026 | 4 |
| DAVID MONTOYA AGUILAR | 20-03-2025 | - | 4 |
| EMILIO DIAZ ARCENEGUI | 08-10-2025 | 07-06-2026 | 4 |
| ENRIQUE MIGUEZ MEJIAS | 11-02-2025 | 14-03-2025 | 4 |
| ERNESTO RODRIGUEZ GARCIA | 10-01-2024 | 09-03-2025 | 10 |
| ERNESTO RODRIGUEZ GARCIA (2º periodo)| 16-09-2025 | 24-05-2026 | 4 |
| ESTHER DOBLADO SANTOS | 10-04-2025 | 14-04-2025 | - |
| EVA MARIA PINTO AVILA | 06-07-2022 | 29-02-2024 | 6 |
| FELIX MARIA BOJE LOPEZ | 19-12-2022 | 04-01-2024 | 6 |
| FERNANDO LIGER DIANEZ | 22-11-2024 | 23-02-2025 | 4 |
| FERNANDO TIRADO LOPEZ | 06-11-2020 | 06-01-2025 | 10 |
| FRANCISCO GOMEZ MOLINA | 25-11-2025 | 18-10-2026 | 4 |
| FRANCISCO JAVIER COLADO MARTIN | 22-04-2024 | 11-10-2024 | 4 |
| FRANCISCO JAVIER SANCHEZ DIAZ | 23-12-2025 | 16-01-2026 | 4 |
| FRANCISCO JAVIER SERRANO SIMON | 28-09-2021 | 02-06-2024 | 12 |
| FRANCISCO JAVIER SERRANO SIMON (2º) | 01-07-2024 | 06-07-2025 | 10 |
| GABRIEL RODRIGUEZ RODRIGUEZ | 25-03-2025 | 13-04-2025 | 4 |
| GONZALO FERNANDEZ SANCHEZ | 04-06-2024 | 28-03-2025 | 4 |
| ISMAEL CRUZADO GONZALEZ | 12-09-2024 | 21-02-2025 | - |
| ISMAEL CRUZADO GONZALEZ (2º periodo) | 15-01-2026 | 15-03-2026 | 4 |
| IVAN FERNANDEZ ARCOS | 17-06-2022 | 29-03-2024 | 6 |
| IVAN FERNANDEZ ARCOS (2º periodo) | 04-12-2024 | 02-02-2025 | 4 |
| IVAN FIDALGO DAVYDOVA | 09-01-2025 | 27-06-2025 | 4 |
| JAVIER GALVEZ GONZALEZ | 12-08-2025 | 28-06-2026 | 4 |
| JAVIER RAMON GARCIA | 17-03-2026 | 28-06-2026 | 2 |
| JESUS DORMIDO RODRIGUEZ | 18-12-2024 | 09-01-2025 | 4 |
| JESUS JAEN RUBIO | 29-04-2026 | - | 4 |
| JESUS SANCHEZ BARRERA | 26-05-2026 | - | 4 |
| JORGE SANTOS DIAZ | 09-05-2024 | 14-07-2024 | 4 |
| JOSE DE LOS SANTOS RODRIGUEZ | 11-01-2024 | 21-02-2024 | 6 |
| JOSE ESPIÑEIRA JIMENEZ | 08-04-2025 | 01-10-2025 | 4 |
| JOSE LUIS MARCHENA SANCHEZ | 12-02-2026 | 25-10-2026 | 4 |
| JOSE MIGUEL PINEDA LOPEZ | 05-11-2021 | 23-02-2025 | 6 |
| JUAN ANTONIO VALDERRAMA BUSTILLO | 18-11-2025 | - | 4 |
| JUAN CARLOS BURGOS ALVAREZ | 20-05-2020 | 27-06-2025 | 10 |
| JUAN MANUEL CAMPOS GARCIA | 23-09-2025 | 30-09-2025 | 20 |
| JUAN PENA SERRANO | 09-06-2026 | - | 4 |
| LUCIA CACERES SANCHEZ | 01-08-2024 | 07-10-2024 | 10 |
| LUIS MIGUEL SANCHEZ RODRIGUEZ | 16-09-2024 | 31-05-2026 | 6 |
| MANUEL ALBERTO GARCIA POZO | 07-03-2024 | 30-06-2024 | 4 |
| MANUEL BAENA BOZA | 12-03-2026 | 18-09-2026 | 4 |
| MANUEL CAMPANARIO PEÑASCAL | 14-12-2023 | 08-12-2024 | 6 |
| MANUEL FERNANDEZ CASADO | 17-09-2024 | 17-09-2025 | 30 |
| MANUEL FERNANDEZ CASADO (2º periodo) | 01-07-2026 | 30-08-2026 | 4 |
| MANUEL JESUS SALAS CARRILLO | 03-07-2025 | 05-07-2025 | 2 |
| MANUEL JESUS SALAS CARRILLO (2º) | 04-09-2025 | 07-12-2025 | 2 |
| MANUEL MUNIZ DOBLADO | 05-08-2025 | - | 4 |
| MANUEL RAMOS CAMPOS | 09-07-2025 | 21-06-2026 | 4 |
| MANUEL RAMOS CAMPOS (2º periodo) | 16-07-2026 | - | 2 |
| MARCO ANTONI MARTIN ARRIAZA | 15-05-2025 | 17-08-2025 | 4 |
| MARCO ANTONIO MORETA PEREZ | 15-01-2025 | 13-04-2025 | 4 |
| MARIA ISABEL MEJIAS JIMENEZ | 02-03-2021 | - | 30 |
| MARIO JAEN RUBIO | 23-12-2025 | 18-09-2026 | 4 |
| MARIO LLORI GONZALEZ | 22-05-2025 | 13-12-2025 | 4 |
| MARIO PARRILLA PONCE | 22-01-2026 | 08-03-2026 | 4 |
| MARTA LOZANO MOLINA | 02-02-2026 | 31-05-2026 | 10 |
| MIGUEL ANTONIO CAVA GONZALEZ | 12-09-2024 | 12-09-2025 | 30 |
| MIGUEL ANTONIO CAVA GONZALEZ (2º) | 13-09-2025 | - | 6 |
| MIGUEL MARTIN MORENO | 27-10-2026 | - | 4 |
| MIRIAN ODALIZ RIOS MORALES | 09-10-2024 | 01-12-2024 | 4 |
| MOHAMMED EL ARFAOUI CHIBOUB | 21-01-2021 | 02-02-2025 | 10 |
| NICOLAS PINEDA LOPEZ | 25-04-2024 | 31-08-2024 | 4 |
| NICOLAS PINEDA LOPEZ (2º periodo) | 21-12-2024 | 06-01-2025 | 4 |
| NICOLAS PINEDA LOPEZ (3º periodo) | 04-09-2025 | 30-06-2026 | 4 |
| PABLO CANOVAS TORRES | 11-03-2026 | - | 4 |
| PABLO DORADO LOPEZ | 12-02-2026 | 08-04-2026 | 4 |
| PABLO PEREZ DOBLADO | 23-11-2023 | 08-08-2025 | 10 |
| PABLO SUAREZ CASADO | 07-10-2024 | 05-12-2024 | - |
| PEDRO JOSE JIMENEZ POZO | 01-04-2024 | 18-04-2024 | 6 |
| PEDRO JOSE JIMENEZ POZO (2º periodo)| 08-08-2024 | 05-12-2024 | 4 |
| PEDRO JOSE JIMENEZ POZO (3º periodo)| 25-12-2024 | 02-02-2025 | 4 |
| PEDRO MORENO QUIÑONES | 01-07-2025 | 24-04-2026 | 4 |
| RAFAEL GARCIA POZO | 09-11-2023 | 09-02-2025 | 6 |
| RAFAEL GARCIA POZO (2º periodo) | 04-09-2025 | 30-06-2026 | 4 |
| RAUL PEÑA GARCIA | 02-04-2025 | 03-08-2025 | 4 |
| RICARDO HIDALGO BEJARANO | 11-09-2024 | 27-10-2024 | - |
| ROBERTO ALVAREZ ROMANO | 11-05-2023 | 30-06-2024 | 6 |
| RUBEN DOMINGUEZ FERNANDEZ | 29-04-2024 | 10-11-2024 | 4 |
| RUBEN PEREZ PEREIRA | 01-04-2025 | 14-05-2025 | 4 |
| RUBEN REINA LEON | 28-10-2024 | 29-06-2025 | 4 |
| RUBEN REINA LEON (2º periodo) | 11-10-2025 | 08-11-2025 | 4 |
| SANTIAGO SANMARTIN PEREZ | 12-08-2022 | 12-01-2025 | 6 |
| SEBASTIAN FUENTES FERNANDEZ | 29-09-2025 | 14-06-2026 | 4 |
| SERGIO CRESPILLO SENES | 16-11-2023 | 28-01-2024 | 6 |
| YASMANI LEDESMA PEREZ | 16-12-2025 | 04-10-2026 | 4 |
| YERAI JIMENEZ BORREGO | 27-02-2025 | 04-04-2025 | 4 |
| YERAI JIMENEZ BORREGO (2º periodo) | 15-04-2025 | 29-06-2025 | 4 |

## Próximos Pasos Recomendados para el Agente
1. Para generar futuros cuadrantes semanales, cruza la fecha deseada con la columna `Fecha Inicio` y `Fecha Fin` de la tabla anterior para obtener el personal activo.
2. Excluye a los perfiles que no sean de reparto directo si así se requiere (ej. María Isabel Mejías).
3. Utiliza como referencia el HTML generado previamente ("Cuadrante Semana 40 - Marzo 2026") para mantener la estructura visual, la concentración de cargas hacia el fin de semana y los tiempos mínimos de turno de 1,5 horas.