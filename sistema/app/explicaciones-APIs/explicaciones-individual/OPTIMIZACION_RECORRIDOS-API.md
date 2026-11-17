# API Optimización de Recorridos

---

## Idea principal

Flujo: **App web** → (coordenadas desordenadas) → **API de optimización** → **Servicio OSRM**, y de vuelta: OSRM → API → App web con el **recorrido optimizado / coordenadas ordenadas**.

---

## Endpoint

```
POST https://optimizacionapi.vercel.app/api/optimizacion
```

Body de la petición:

```json
{
  "coordenadas": [
    {"lat": -34.6037, "lon": -58.3816},
    {"lat": -34.5700, "lon": -58.4300},
    {"lat": -34.5900, "lon": -58.3900},
    {"lat": -34.5450, "lon": -58.4500},
    ...
  ]
}
```

> **IMPORTANTE:** siempre la primera coordenada va a ser el punto de partida y la última coordenada el punto de destino. Solo ordena los puntos intermedios.

---

## Ejemplo

### Entrada

```json
{
  "coordenadas": [
    {"lat": -38.7196, "lon": -62.2724},
    {"lat": -38.0055, "lon": -57.5562},
    {"lat": -37.3217, "lon": -59.1332},
    {"lat": -34.6037, "lon": -58.3816},
    {"lat": -34.9214, "lon": -57.9545}
  ]
}
```

### Salida

```json
{
  "coordenadas": [
    {"lat": -38.7196, "lon": -62.2724},
    {"lat": -37.3217, "lon": -59.1332},
    {"lat": -38.0055, "lon": -57.5562},
    {"lat": -34.6037, "lon": -58.3816},
    {"lat": -34.9214, "lon": -57.9545}
  ]
}
```

Visualización: mapa con coordenadas desordenadas (Bahía Blanca, Mar del Plata, Tandil, Buenos Aires/AMBA, La Plata) y el mismo mapa con el recorrido optimizado (Bahía Blanca → Tandil → Mar del Plata → Buenos Aires/AMBA → La Plata).

---

## ¿Cómo funciona OSRM?

1. **Modela el mapa como un grafo:** OSRM utiliza datos de OpenStreetMap para representar intersecciones → nodos, calles → aristas, tiempo/distancia → peso de la arista.
2. **Calcula rutas entre puntos:** busca caminos por la red vial, utilizando algoritmos de enrutamiento como **CH (Contraction Hierarchies)** o **MLD (Multi-Level Dijkstra)** para acelerar el cálculo de rutas.
3. **Determina el orden de las visitas:** el servicio `trip` de OSRM determina el orden de visita buscando minimizar el costo total del recorrido.

---

## Cualquier duda o sugerencia

- Male Carrasco Dattoli
- Marian Alfonso
- Dani Calizaya Villamonte
- Juan Escudero

https://optimizacionapi.vercel.app/
