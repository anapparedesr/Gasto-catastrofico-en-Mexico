"""Figuras del reporte final.

Todo sale de outputs/ y de data/processed/hogares_modelo.csv, no se vuelve a
entrenar nada. Las figuras quedan en outputs/figuras/ junto a las de 05_evaluacion.

    uv run python reporte/generar_figuras.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
OUT = RAIZ / "outputs"
FIG = OUT / "figuras"
FIG.mkdir(parents=True, exist_ok=True)

# misma paleta que las figuras de 05_evaluacion
AZUL, NARANJA, AQUA, AMARILLO = "#257de0", "#f47230", "#00b894", "#f2a600"
GRIS, TEXTO = "#666666", "#191919"

plt.rcParams.update({
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": GRIS,
    "axes.labelcolor": GRIS,
    "xtick.color": GRIS,
    "ytick.color": GRIS,
    "axes.grid": True,
    "grid.color": "#e6e6e6",
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,
    "axes.titlesize": 11,
    "axes.titlelocation": "left",
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})


def guardar(fig, nombre):
    fig.savefig(FIG / nombre)
    plt.close(fig)
    print("ok", nombre)


def tasa_ponderada(d, col):
    return (d[col] * d["factor"]).sum() / d["factor"].sum()


# ---------------------------------------------------------------------------
# 1. ¿Quién cae en GC? prevalencia ponderada por perfil de hogar
# ---------------------------------------------------------------------------
d = pd.read_csv(RAIZ / "data/processed/hogares_modelo.csv",
                usecols=["gasto_catastrofico", "factor", "rural", "est_socio",
                         "hay_65mas", "hay_discapacidad", "alguien_ss"])
d = d.dropna(subset=["gasto_catastrofico"])
nacional = tasa_ponderada(d, "gasto_catastrofico")

grupos = [
    ("Rural", d["rural"] == 1),
    ("Urbano", d["rural"] == 0),
    ("Estrato bajo", d["est_socio"] == 1),
    ("Estrato alto", d["est_socio"] == 4),
    ("Con adulto de 65+", d["hay_65mas"] == 1),
    ("Sin adulto de 65+", d["hay_65mas"] == 0),
    ("Con discapacidad", d["hay_discapacidad"] == 1),
    ("Sin discapacidad", d["hay_discapacidad"] == 0),
    ("Sin seguridad social", d["alguien_ss"] == 0),
    ("Con seguridad social", d["alguien_ss"] == 1),
]
filas = [(n, 100 * tasa_ponderada(d[m], "gasto_catastrofico")) for n, m in grupos]

fig, ax = plt.subplots(figsize=(6.4, 3.8))
nombres = [f[0] for f in filas][::-1]
valores = [f[1] for f in filas][::-1]
# el grupo de mayor riesgo de cada par en azul, el de menor en gris claro
colores = [AZUL if i % 2 == 1 else "#b7c9e0" for i in range(len(filas))]
y = np.arange(len(filas))
ax.barh(y, valores, color=colores, height=0.62)
for yi, v in zip(y, valores):
    ax.text(v + 0.1, yi, f"{v:.1f}%", va="center", fontsize=9, color=TEXTO)
ax.axvline(100 * nacional, color=GRIS, ls="--", lw=1)
ax.text(100 * nacional + 0.08, len(filas) - 0.4, f"nacional {100 * nacional:.1f}%",
        fontsize=8.5, color=GRIS)
ax.set_yticks(y, nombres)
ax.set_xlabel("hogares con gasto catastrófico (%, ponderado)")
ax.grid(axis="y", visible=False)
ax.set_xlim(0, max(valores) * 1.18)
ax.set_title("El riesgo se concentra en perfiles identificables")
guardar(fig, "prevalencia_grupos.png")


# ---------------------------------------------------------------------------
# 2. Cobertura en el top-k: a cuántos GC llegamos según el presupuesto
# ---------------------------------------------------------------------------
tk = pd.read_csv(OUT / "top_k_test.csv")
etiquetas = {"logistica": "Logística", "arbol": "Árbol",
             "random_forest": "Random forest", "boosting": "Boosting"}
colores_mod = {"logistica": AZUL, "arbol": NARANJA,
               "random_forest": AQUA, "boosting": AMARILLO}
cortes = ["10%", "20%", "30%"]
x = np.arange(len(cortes))
ancho = 0.19

fig, ax = plt.subplots(figsize=(6.4, 3.6))
for i, m in enumerate(etiquetas):
    v = [100 * tk.query("modelo == @m and top == @c")["recall pond."].item() for c in cortes]
    ax.bar(x + (i - 1.5) * ancho, v, ancho * 0.9, color=colores_mod[m], label=etiquetas[m])
    if m == "logistica":
        for xi, vi in zip(x, v):
            ax.text(xi - 1.5 * ancho, vi + 1.2, f"{vi:.0f}%", ha="center",
                    fontsize=8.5, color=TEXTO)
# selección al azar: cubrir k% de los hogares alcanza k% de los GC
for xi, k in zip(x, [10, 20, 30]):
    ax.plot([xi - 2 * ancho, xi + 2 * ancho], [k, k], color=GRIS, ls="--", lw=1.2)
ax.plot([], [], color=GRIS, ls="--", lw=1.2, label="Al azar")
ax.set_xticks(x, [f"Top {c} de hogares" for c in cortes])
ax.set_ylabel("% de los hogares con GC alcanzados")
ax.set_ylim(0, 80)
ax.grid(axis="x", visible=False)
ax.legend(frameon=False, ncol=5, fontsize=8.5, loc="upper left")
ax.set_title("Recall ponderado en test según el tamaño del programa")
guardar(fig, "recall_topk.png")


# ---------------------------------------------------------------------------
# 3. Lo que aportan las variables de personas (afiliación, discapacidad...)
# ---------------------------------------------------------------------------
bp = pd.read_csv(OUT / "base_vs_poblacion_test.csv", index_col=0)
filas = [("Total", "recall top 20%"),
         ("Rural", "recall top 20%, rural"),
         ("Urbano", "recall top 20%, urbano")]

fig, ax = plt.subplots(figsize=(6.4, 2.6))
for i, (nombre, fila) in enumerate(filas[::-1]):
    b, p = 100 * bp.loc[fila, "base"], 100 * bp.loc[fila, "con población"]
    lo, hi = 100 * bp.loc[fila, "IC 95% bajo"], 100 * bp.loc[fila, "IC 95% alto"]
    ax.plot([b, p], [i, i], color="#c8c8c8", lw=2.5, zorder=1)
    ax.scatter(b, i, s=60, color=NARANJA, zorder=2, edgecolor="white", lw=1.5)
    ax.scatter(p, i, s=60, color=AZUL, zorder=3, edgecolor="white", lw=1.5)
    ax.text(max(b, p) + 1.5, i, f"+{p - b:.0f} pts (IC 95%: {lo:.0f} a {hi:.0f})",
            va="center", fontsize=8.5, color=TEXTO)
ax.scatter([], [], color=NARANJA, s=40, label="Solo concentrado (base)")
ax.scatter([], [], color=AZUL, s=40, label="Con datos de personas")
ax.set_yticks(range(len(filas)), [f[0] for f in filas][::-1])
ax.set_xlim(25, 100)
ax.set_xlabel("% de los hogares con GC en el top 20% (test, ponderado)")
ax.grid(axis="y", visible=False)
ax.legend(frameon=False, fontsize=8.5, loc="lower right")
ax.set_title("Agregar afiliación y discapacidad mejora sobre todo lo urbano")
guardar(fig, "base_vs_poblacion.png")


# ---------------------------------------------------------------------------
# 4. Importancia por permutación de la logística (top 10)
# ---------------------------------------------------------------------------
imp = pd.read_csv(OUT / "importancia_permutacion.csv", index_col=0)["logistica"]
imp = imp.sort_values(ascending=False).head(10)[::-1]
nombres = {
    "tot_integ": "Tamaño del hogar",
    "entidad": "Entidad federativa",
    "edad_jefe_grupo": "Edad del jefe(a)",
    "prop_sin_afiliacion": "% de integrantes sin afiliación",
    "tam_loc": "Tamaño de localidad",
    "prop_ocupados": "% de integrantes ocupados",
    "hay_discapacidad": "Alguien con discapacidad",
    "hay_dificultad_leve": "Alguien con dificultad leve",
    "prop_ss": "% con seguridad social",
    "num_discapacidad": "Núm. de personas con discapacidad",
    "hay_mujer_fertil": "Mujer de 15 a 49 años",
    "jefe_en_pareja": "Jefe(a) vive en pareja",
}

fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.barh([nombres.get(i, i) for i in imp.index], 1000 * imp.values, color=AZUL, height=0.62)
ax.set_xlabel("caída en PR-AUC al desordenar la variable (×1000)")
ax.grid(axis="y", visible=False)
ax.set_title("Qué mira el modelo para ordenar a los hogares")
guardar(fig, "importancia_logistica.png")


# ---------------------------------------------------------------------------
# 5. Fuga de información: lo que pasa si se usan variables prohibidas
# ---------------------------------------------------------------------------
s = pd.read_csv(OUT / "sensibilidad_cv.csv").groupby("prueba", sort=False)["pr_auc"].mean()
# las pruebas de fuga se corrieron con boosting, se comparan contra boosting sin fuga
pruebas = [
    ("Sin fuga (variables permitidas)", "boosting (referencia)", AZUL),
    ("+ ingreso en pesos", "boosting + ingreso monetario", "#b0b0b0"),
    ("+ gasto en salud", "boosting + salud", "#b0b0b0"),
]
fig, ax = plt.subplots(figsize=(6.4, 2.3))
for i, (nombre, clave, c) in enumerate(pruebas[::-1]):
    v = s[clave]
    ax.barh(i, v, color=c, height=0.6)
    ax.text(v + 0.008, i, f"{v:.3f}", va="center", fontsize=9, color=TEXTO)
ax.axvline(0.035, color=GRIS, ls="--", lw=1)
ax.text(0.04, 0.5, "azar (0.035)", va="center", fontsize=8.5, color=GRIS)
ax.set_yticks(range(len(pruebas)), [p[0] for p in pruebas][::-1])
ax.set_xlim(0, 0.68)
ax.set_xlabel("PR-AUC de boosting, promedio en validación cruzada (train)")
ax.grid(axis="y", visible=False)
ax.set_title("Un modelo con fuga se ve excelente pero no sirve en campo")
guardar(fig, "fuga.png")


# ===========================================================================
# Figuras adicionales
# ===========================================================================
d = pd.read_csv(RAIZ / "data/processed/hogares_modelo.csv",
                usecols=["gasto_catastrofico", "factor", "rural", "entidad", "tot_integ",
                         "edad_jefe_grupo", "educa_jefe_grupo", "ing_disponible",
                         "salud", "ambul_serv", "aten_hosp", "medic_prod"])
d = d.dropna(subset=["gasto_catastrofico"])
gc = d["gasto_catastrofico"] == 1


# ---------------------------------------------------------------------------
# 6. Hogar típico con y sin GC: cuánto se come la salud de la capacidad de pago
# ---------------------------------------------------------------------------
tipicos = [("Hogar típico\ncon GC", d.loc[gc, "ing_disponible"].median(), d.loc[gc, "salud"].median()),
           ("Hogar típico sin GC\nque gastó en salud",
            d.loc[~gc & (d.salud > 0), "ing_disponible"].median(),
            d.loc[~gc & (d.salud > 0), "salud"].median())]
fig, ax = plt.subplots(figsize=(6.4, 2.3))
for i, (n, cap, sal) in enumerate(tipicos[::-1]):
    ax.barh(i, cap / 1000, color="#dbe6f3", height=0.55)
    ax.barh(i, sal / 1000, color=NARANJA, height=0.55)
    ax.plot([0.3 * cap / 1000] * 2, [i - 0.36, i + 0.36], color=TEXTO, lw=1.3)
    ax.text(cap / 1000 + 0.6, i, f"capacidad de pago ${cap / 1000:,.1f} mil", va="center",
            fontsize=8.5, color=TEXTO)
    ax.text(sal / 1000 + 0.4, i - 0.42, f"salud ${sal / 1000:,.1f} mil ({100 * sal / cap:.0f}%)",
            va="center", fontsize=8.5, color=NARANJA)
ax.text(0.3 * tipicos[1][1] / 1000, 1.43, "umbral 30%", ha="center", fontsize=8, color=TEXTO)
ax.set_yticks([0, 1], [t[0] for t in tipicos][::-1])
ax.set_xlim(0, 60)
ax.set_ylim(-0.75, 1.65)
ax.set_xlabel("miles de pesos en el trimestre (mediana)")
ax.grid(axis="y", visible=False)
ax.set_title("En un hogar con GC, la salud se lleva más de la mitad de lo disponible")
guardar(fig, "hogar_tipico.png")


# ---------------------------------------------------------------------------
# 7. En qué se gasta: composición del gasto en salud
# ---------------------------------------------------------------------------
partes = [("Consultas", "ambul_serv", AZUL), ("Hospitalización", "aten_hosp", NARANJA),
          ("Medicinas", "medic_prod", AQUA)]
fig, ax = plt.subplots(figsize=(6.4, 1.9))
for i, (n, sub) in enumerate([("Sin GC", d[~gc]), ("Con GC", d[gc])]):
    tot = (sub["salud"] * sub["factor"]).sum()
    izq = 0
    for etiqueta, col, c in partes:
        v = 100 * (sub[col] * sub["factor"]).sum() / tot
        ax.barh(i, v, left=izq, color=c, height=0.6, edgecolor="white", lw=2,
                label=etiqueta if i == 0 else None)
        ax.text(izq + v / 2, i, f"{v:.0f}%", ha="center", va="center", fontsize=9,
                color="white", fontweight="bold")
        izq += v
ax.set_yticks([0, 1], ["Sin GC", "Con GC"])
ax.set_xlim(0, 100)
ax.set_xticks([])
ax.grid(False)
ax.spines["bottom"].set_visible(False)
ax.legend(frameon=False, ncol=3, fontsize=8.5, loc="upper center", bbox_to_anchor=(0.5, -0.02))
ax.set_title("El GC viene de hospitalizaciones, no de medicinas")
guardar(fig, "composicion_salud.png")


# ---------------------------------------------------------------------------
# 8. Dónde están los casos: urbano vs rural
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(6.4, 1.9))
for i, (n, sub) in enumerate([("Hogares con GC", d[gc]), ("Todos los hogares", d)]):
    u = 100 * sub.loc[sub.rural == 0, "factor"].sum() / sub["factor"].sum()
    ax.barh(i, u, color=AZUL, height=0.6, edgecolor="white", lw=2, label="Urbano" if i == 0 else None)
    ax.barh(i, 100 - u, left=u, color=AMARILLO, height=0.6, edgecolor="white", lw=2,
            label="Rural" if i == 0 else None)
    ax.text(u / 2, i, f"{u:.0f}%", ha="center", va="center", color="white", fontweight="bold")
    ax.text(u + (100 - u) / 2, i, f"{100 - u:.0f}%", ha="center", va="center", color=TEXTO,
            fontweight="bold")
ax.set_yticks([0, 1], ["Hogares con GC", "Todos los hogares"])
ax.set_xlim(0, 100)
ax.set_xticks([])
ax.grid(False)
ax.spines["bottom"].set_visible(False)
ax.legend(frameon=False, ncol=2, fontsize=8.5, loc="upper center", bbox_to_anchor=(0.5, -0.02))
ax.set_title("Lo rural tiene más riesgo, pero dos de cada tres casos son urbanos")
guardar(fig, "urbano_rural.png")


# ---------------------------------------------------------------------------
# 9. Prevalencia por entidad
# ---------------------------------------------------------------------------
abrev = ["AGS", "BC", "BCS", "CAMP", "COAH", "COL", "CHIS", "CHIH", "CDMX", "DGO", "GTO", "GRO",
         "HGO", "JAL", "MEX", "MICH", "MOR", "NAY", "NL", "OAX", "PUE", "QRO", "QROO", "SLP",
         "SIN", "SON", "TAB", "TAMS", "TLAX", "VER", "YUC", "ZAC"]
ent = (d.assign(w=d.gasto_catastrofico * d.factor).groupby("entidad")[["w", "factor"]].sum())
ent = (100 * ent["w"] / ent["factor"]).sort_values()
nac = 100 * tasa_ponderada(d, "gasto_catastrofico")
fig, ax = plt.subplots(figsize=(6.4, 3.0))
cols = [NARANJA if v > nac * 1.25 else ("#b7c9e0" if v < nac * 0.8 else AZUL) for v in ent]
ax.bar(range(len(ent)), ent.values, color=cols, width=0.75)
ax.axhline(nac, color=GRIS, ls="--", lw=1)
ax.text(-0.5, nac + 0.15, f"nacional {nac:.1f}%", fontsize=8.5, color=GRIS)
ax.set_xticks(range(len(ent)), [abrev[i - 1] for i in ent.index], rotation=90, fontsize=7.5)
ax.set_ylabel("% de hogares con GC")
ax.grid(axis="x", visible=False)
ax.set_title("El riesgo cambia más del triple de un estado a otro")
guardar(fig, "entidades.png")


# ---------------------------------------------------------------------------
# 10. Tamaño del hogar y edad del jefe (las dos variables más importantes del hogar)
# ---------------------------------------------------------------------------
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.4, 2.6), sharey=True)
t = d.assign(tam=d.tot_integ.clip(upper=7))
r = t.groupby("tam").apply(lambda x: 100 * tasa_ponderada(x, "gasto_catastrofico"))
a1.bar(r.index, r.values, color=AZUL, width=0.7)
a1.set_xticks(r.index, [str(i) if i < 7 else "7+" for i in r.index])
a1.set_xlabel("integrantes del hogar")
a1.set_ylabel("% de hogares con GC")
a1.set_title("Tamaño del hogar")
orden = ["<30", "30-44", "45-59", "60-74", "75+"]
r = d.groupby("edad_jefe_grupo").apply(lambda x: 100 * tasa_ponderada(x, "gasto_catastrofico"))[orden]
a2.bar(range(5), r.values, color=AZUL, width=0.7)
a2.set_xticks(range(5), [o.replace("-", "–") for o in orden])
a2.set_xlabel("edad del jefe(a)")
a2.set_title("Edad del jefe(a)")
for a in (a1, a2):
    a.grid(axis="x", visible=False)
fig.suptitle("Hogares chicos y con jefes mayores: más riesgo", x=0.02, ha="left", fontsize=11)
fig.tight_layout()
guardar(fig, "tamano_edad.png")


# ---------------------------------------------------------------------------
# 11. Validación cruzada: PR-AUC por partición
# ---------------------------------------------------------------------------
cv = pd.read_csv(OUT / "modelos_cv.csv").query("conjunto == 'con_poblacion'")
orden_m = [("dummy", "Referencia"), ("arbol", "Árbol"), ("random_forest", "Random forest"),
           ("boosting", "Boosting"), ("logistica", "Logística")]
fig, ax = plt.subplots(figsize=(6.4, 2.6))
for i, (m, n) in enumerate(orden_m):
    v = cv.query("modelo == @m")["pr_auc"]
    c = AZUL if m == "logistica" else GRIS
    ax.scatter(v, [i] * len(v), s=36, color=c, alpha=0.55, edgecolor="white", lw=1)
    ax.scatter(v.mean(), i, s=120, marker="|", color=TEXTO, lw=2)
    ax.text(v.max() + 0.004, i, f"{v.mean():.3f}", va="center", fontsize=8.5, color=TEXTO)
ax.set_yticks(range(len(orden_m)), [o[1] for o in orden_m])
ax.set_xlabel("PR-AUC en cada una de las 5 particiones (raya = promedio)")
ax.grid(axis="y", visible=False)
ax.set_xlim(0, 0.18)
ax.set_title("Los modelos complejos no le ganan a la logística")
guardar(fig, "cv_modelos.png")


# ---------------------------------------------------------------------------
# 12. Recall por grupo
# ---------------------------------------------------------------------------
g = pd.read_csv(OUT / "grupos_test.csv")
nombres_g = {"rural": "Rural", "urbana": "Urbana", "1 bajo": "Estrato bajo",
             "2 medio bajo": "Medio bajo", "3 medio alto": "Medio alto", "4 alto": "Estrato alto",
             "jefa": "Jefa", "jefe": "Jefe"}
fig, ax = plt.subplots(figsize=(6.4, 3.0))
ypos, etiquetas_y, y = [], [], 0
color_g = {"localidad": AZUL, "estrato": AQUA, "jefatura": AMARILLO}
for grupo, sub in g.groupby("grupo", sort=False):
    for _, f in sub.iterrows():
        v = 100 * f["recall en el top 20%"]
        ax.barh(y, v, color=color_g[grupo], height=0.65)
        ax.text(v + 1, y, f"{v:.0f}%", va="center", fontsize=8.5, color=TEXTO)
        ypos.append(y)
        etiquetas_y.append(nombres_g[f["valor"]])
        y += 1
    y += 0.6
ax.axvline(55.6, color=GRIS, ls="--", lw=1)
ax.text(56.5, -0.75, "total 56%", fontsize=8.5, color=GRIS)
ax.set_ylim(y - 1.1, -1.1)
ax.set_yticks(ypos, etiquetas_y)

ax.set_xlim(0, 85)
ax.set_xlabel("% de los hogares con GC del grupo alcanzados en el top 20% nacional")
ax.grid(axis="y", visible=False)
ax.set_title("El modelo detecta mejor lo rural que lo urbano")
guardar(fig, "recall_grupos.png")


# ---------------------------------------------------------------------------
# 13. Conformal: cómo quedan repartidos los hogares
# ---------------------------------------------------------------------------
cf = pd.read_csv(OUT / "conformal_test.csv", index_col=[0, 1]).loc[("Mondrian", "pond.")]
trozos = [("{1}  atender primero", cf["% {1}"], NARANJA, "white"),
          ("{0,1}  verificar", cf["% {0, 1}"], "#dbe6f3", TEXTO),
          ("{0}  al final de la lista", cf["% {0}"], AZUL, "white")]
fig, ax = plt.subplots(figsize=(6.4, 1.6))
izq = 0
for n, v, c, ct in trozos:
    ax.barh(0, v, left=izq, color=c, height=0.6, edgecolor="white", lw=2, label=n)
    ax.text(izq + v / 2, 0, f"{v:.0f}%", ha="center", va="center", color=ct, fontweight="bold")
    izq += v
ax.set_xlim(0, 100)
ax.set_yticks([])
ax.set_xticks([])
ax.grid(False)
ax.spines["bottom"].set_visible(False)
ax.spines["left"].set_visible(False)
ax.legend(frameon=False, ncol=3, fontsize=8.5, loc="upper center", bbox_to_anchor=(0.5, -0.02))
ax.set_title("Conjuntos conformal al 90% (hogares del país, prueba)")
guardar(fig, "conformal.png")


# ---------------------------------------------------------------------------
# 14. Sensibilidad: qué mueve el desempeño
# ---------------------------------------------------------------------------
s = pd.read_csv(OUT / "sensibilidad_cv.csv").groupby("prueba", sort=False)["pr_auc"].mean()
pruebas = [
    ("Quitar la entidad", "sin entidad"),
    ("Quitar discapacidad", "sin discapacidad"),
    ("Solo tabla de hogares (base)", "logística base"),
    ("Entrenar con factor de expansión", "entrenar con factor"),
    ("Entrenar con 25% de los datos", "logística 25% de las UPMs"),
    ("Pesos de clase balanceados", "logística balanceada"),
    ("Particiones al azar (no por UPM)", "folds al azar"),
    ("Agregar indicadores de ingreso", "+ todos los proxys"),
]
ref = s["logística (referencia)"]
pruebas = sorted(pruebas, key=lambda p: s[p[1]])
fig, ax = plt.subplots(figsize=(6.4, 3.0))
for i, (n, k) in enumerate(pruebas):
    v = s[k]
    c = NARANJA if v < ref - 0.004 else (AQUA if v > ref + 0.004 else GRIS)
    ax.plot([ref, v], [i, i], color="#d0d0d0", lw=2, zorder=1)
    ax.scatter(v, i, s=55, color=c, zorder=2, edgecolor="white", lw=1.2)
    ax.text(max(v, ref) + 0.0012, i, f"{v:.3f}", va="center", fontsize=8.5, color=TEXTO)
ax.axvline(ref, color=AZUL, lw=1.2)
ax.text(ref, len(pruebas) - 0.3, f"modelo elegido {ref:.3f}", ha="center", fontsize=8.5, color=AZUL)
ax.set_yticks(range(len(pruebas)), [p[0] for p in pruebas])
ax.set_xlim(0.105, 0.142)
ax.set_ylim(-0.6, len(pruebas) + 0.1)
ax.set_xlabel("PR-AUC promedio en validación cruzada")
ax.grid(axis="y", visible=False)
ax.set_title("Lo que más mueve el resultado es la información, no el ajuste")
guardar(fig, "sensibilidad.png")
