# TFG-Analisis-Requisitos
Sistema de análisis y documentación de requisitos software mediante inteligencia artificial

## Descripción del proyecto

Este respositorio contiene el código desarrollado para mi Trabajo de Fin de Grado (TFG) de la Universidad Internacional de La Rioja (UNIR)

El proyecto se centra en el uso de modelos de lenguaje (LLM) para apoyar el análisis y la documentación de requisitos software.

El objetivo principal es comparar dos soluciones: una basada en un único agente de inteligencia artificial y otra formada por varios agentes especializados.
Ambas soluciones utilizarán el mismo modelo de lenguaje, **Llama 3.2 3B**, ejecutado localmente mediante **Ollama**.

##Objetivos

Los principales objetivos del proyecto son:
- Desarrollar un sistema basado en un único agente.
- Diseñar e implementar un sistema multiagente.
- Identificar ambigüedades, contradicciones, duplicidades y requisitos incompletos.
- Comparar los resultados obtenidos por ambas arquitecturas.
- Evaluar la calidad de los resultados y el tiempo de ejecución.

## Tecnologías utilizadas

- **Python:** lenguaje de programación utilizado.
- **Ollama:** herramienta para ejecutar modelos de lenguaje localmente.
- **Llama 3.2 3B:** modelo de lenguaje empleado.
- **Visual Studio Code:** entorno de desarrollo.
**Git y GitHub:** control de versiones y almacenamiento del código.

## Estructura del proyecto

El respositorio contiene actualmente los siguientes archivos y carpetas:

- `agente_unico.py`: implementación del sistema basado en un único agente.
- `analizar_resultados.py`: análisis de los resultados de las ejecuciones.
- `datos/`: contiene los casos de prueba.
- `resultados/`: contiene los resultados obtenidos en formato JSON.
- `gitignore`: indica los archivos que Git debe ignorar.
- `README.md`: documentación general del proyecto

## Estado actual del proyecto

El proyecto se encuentra en fase de desarrollo.
Actualmente se ha implementado una primera versión del sistema basada en un único agente.

Se dispone de cuatro casos de prueba, cada uno de ellos ejecutado cinco veces. Los resultados se han almacenado en archivos JSON para facilitar su análisis.
La siguiente fase consistirá en desarrollar el sistema multiagente y realizar una evaluación comparativa de ambas arquitecturas.

## Evaluación prevista

La comparación se realizará utilizando el mismo modelo de lenguaje y los mismos casos de prueba para ambas soluciones.
Se analizarán aspectos como:
- Identificación y clasificación de requisitos.
- Detección de ambigüedades y contradicciones.
- Detección de duplicidades e información incompleta.
- Calidad de la documentación generada.
- Tiempo de ejecución.

## Contexto académico

Este proyecto forma parte del Trabajo de Fin de Grado de la Universidad Internacional de La Rioja (UNIR).

Su finalidad es académica y experimental. No se pretende desarrollar un nuevo modelo de inteligencia artificial, sino estudiar cómo utilizar un modelo existente dentro de diferentes arquitecturas para mejorar el análisis de requisitos software.

