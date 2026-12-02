# Cuadrantes TOP INNOVA

Preview interactivo de cuadrantes semanales + export Excel de fichaje y de pedidos (media ped/h, total semanal y oscilación ±%).

## Local

```bash
pip install -r requirements.txt
python -m src.preview --port 8765
```

## Render / Railway

Arranca con `PORT` del entorno:

```bash
python -m src.preview --no-open
```

- HTML + fichajes Excel: OK en cloud  
- PDF: requiere Chrome (puede no estar en free tier)

**Aislado** de GoDelivery / AWS PROD: solo datos JSON locales del repo.
