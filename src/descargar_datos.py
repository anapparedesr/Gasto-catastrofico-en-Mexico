import requests, zipfile, io, pathlib

# concentradohogar: un renglón por hogar, con ingresos y gastos
# poblacion: un renglón por persona (afiliación, discapacidad, edades)
# viviendas: un renglón por vivienda (piso, agua, cuartos)
TABLAS = ["concentradohogar", "poblacion", "viviendas"]
URL = "https://www.inegi.org.mx/contenidos/programas/enigh/nc/2024/microdatos/enigh2024_ns_{}_csv.zip"
destino = pathlib.Path("data/raw")
destino.mkdir(parents=True, exist_ok=True)

for tabla in TABLAS:
    r = requests.get(URL.format(tabla), timeout=300)
    r.raise_for_status()
    zipfile.ZipFile(io.BytesIO(r.content)).extractall(destino)
print("Listo:", sorted(p.name for p in destino.iterdir()))
