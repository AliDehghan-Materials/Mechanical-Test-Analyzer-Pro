import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4

print("=== MECHANICAL TEST ANALYZER PRO ===")

n = int(input("Number of samples to analyze: "))
results_summary = []
plt.figure(figsize=(7, 5))

for i in range(n):
    print(f"\n--- Sample {i+1} ---")
    print("Paste your data (Force[N]   Displacement[mm]), then press Enter TWICE:")
    lines = []
    while True:
        line = input()
        if line.strip() == "":
            break
        lines.append(line)

    forces, disps = [], []
    for line in lines:
        parts = line.strip().replace(",", " ").split()
        if len(parts) >= 2:
            forces.append(float(parts[0]))
            disps.append(float(parts[1]))

    forces = np.array(forces)
    disps = np.array(disps)

    # auto-detect compression or tension
    if np.mean(forces) < 0 or np.mean(disps) < 0:
        print("Detected compression → converting to positive.")
        forces = np.abs(forces)
        disps = np.abs(disps)

    gauge_length = float(input("Gauge length (mm): "))
    shape = input("Cross-section shape (R = rectangular, C = circular): ").strip().lower()
    if shape == "r":
        w = float(input("Width (mm): "))
        t = float(input("Thickness (mm): "))
        area = w * t
    else:
        d = float(input("Diameter (mm): "))
        area = np.pi * (d / 2) ** 2

    # stress–strain
    stress = forces / area
    strain = disps / gauge_length

    # Elastic modulus
    elastic_region = int(len(strain) * 0.05)
    E, _ = np.polyfit(strain[:elastic_region], stress[:elastic_region], 1)

    # 0.2% offset yield
    offset = 0.002
    offset_line = E * (strain - offset)
    idx_yield = np.where(stress >= offset_line)[0]
    yield_strength = stress[idx_yield[0]] if len(idx_yield) > 0 else np.nan

    # UTS and fracture
    UTS = np.max(stress)
    eps_f = np.max(strain)

    # Energy
    energy_absorbed = np.trapz(stress, strain)

    # True stress–strain
    true_strain = []
    true_stress = []
    for e, s in zip(strain, stress):
        if 1 + e > 0:
            true_strain.append(np.log(1 + e))
            true_stress.append(s * (1 + e))
        else:
            true_strain.append(np.nan)
            true_stress.append(np.nan)

    # Save CSV for each sample
    df = pd.DataFrame({
        "Strain": strain,
        "Stress (MPa)": stress,
        "True Strain": true_strain,
        "True Stress (MPa)": true_stress
    })
    csv_name = f"sample_{i+1}_results.csv"
    df.to_csv(csv_name, index=False)

    # store summary
    results_summary.append([
        f"Sample {i+1}",
        f"{E/1e3:.2f}",
        f"{yield_strength:.2f}",
        f"{UTS:.2f}",
        f"{eps_f:.4f}",
        f"{energy_absorbed:.2f}"
    ])

    # plot each sample
    plt.plot(strain, stress, lw=2, label=f"Sample {i+1}")

# plot
plt.xlabel("Strain")
plt.ylabel("Stress (MPa)")
plt.title("Stress–Strain Curves Comparison")
plt.legend()
plt.grid(True, linestyle="--", alpha=0.6)
plt.tight_layout()
plot_name = "comparison_plot.png"
plt.savefig(plot_name, dpi=300)
plt.show()

print("\n✅ Plot saved as 'comparison_plot.png'")
print("💾 Individual CSV files saved for each sample.")

# --- Generate PDF Report ---
pdf_name = "Mechanical_Test_Report.pdf"
doc = SimpleDocTemplate(pdf_name, pagesize=A4)
styles = getSampleStyleSheet()
elements = []

title = Paragraph("Mechanical Test Report", styles["Title"])
elements.append(title)
elements.append(Spacer(1, 12))

# results table
table_data = [["Sample", "E (GPa)", "σy (MPa)", "UTS (MPa)", "εf", "Energy (MJ/m³)"]] + results_summary
table = Table(table_data)
table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
]))
elements.append(table)
elements.append(Spacer(1, 20))

# add plot
elements.append(Image(plot_name, width=400, height=300))
doc.build(elements)

print(f"\n📄 PDF report saved as '{pdf_name}'")
input("\nPress Enter to exit...")
