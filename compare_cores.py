
import pandas as pd

COLS = [
    "function", "compiler", "core", "level",
    "vulnerable", "total", "percentage"
]

def load_summary(filename):
    df = pd.read_csv(filename, header=None, names=COLS)

    # Remove header rows if present
    df = df[df["vulnerable"] != "vulnerable"]

    for col in ["vulnerable", "total", "percentage"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["vulnerable", "total", "percentage"])

    return df


m3 = load_summary("summary_m3_fixed.csv")
m4 = load_summary("summary.csv")

df = pd.concat([m3, m4], ignore_index=True)

# 1. Mean vulnerability percentage
means = (
    df.groupby(["core", "compiler", "level"])["percentage"]
    .mean().round(2).reset_index()
)

means.to_csv("core_comparison_means.csv", index=False)

print("\n=== MEAN VULNERABILITY (%) ===")
print(means.pivot_table(
    index=["compiler", "level"],
    columns="core",
    values="percentage"
).to_string())

# 2. Mean vulnerable points
points = (
    df.groupby(["core", "compiler", "level"])["vulnerable"]
    .mean().round(2).reset_index()
)

points.to_csv("core_comparison_points.csv", index=False)

print("\n=== MEAN VULNERABLE POINTS ===")
print(points.pivot_table(
    index=["compiler", "level"],
    columns="core",
    values="vulnerable"
).to_string())

# 3. Paired comparison
keys = ["function", "compiler", "level"]

wide = df.pivot(
    index=keys,
    columns="core",
    values=["vulnerable", "total", "percentage"]
)

wide.columns = [
    f"{metric}_{core}" for metric, core in wide.columns
]
wide = wide.reset_index()

wide["vulnerable_difference"] = (
    wide["vulnerable_cortex-m4"] -
    wide["vulnerable_cortex-m3"]
)

wide["percentage_difference"] = (
    wide["percentage_cortex-m4"] -
    wide["percentage_cortex-m3"]
)

wide.to_csv("core_comparison_by_function.csv", index=False)

different = wide[
    (wide["vulnerable_cortex-m3"] !=
     wide["vulnerable_cortex-m4"]) |
    (wide["total_cortex-m3"] !=
     wide["total_cortex-m4"])
]

print("\n=== OVERALL COMPARISON ===")
print("M3 configurations:", len(m3))
print("M4 configurations:", len(m4))
print("Paired configurations:", len(wide))
print("Different configurations:", len(different))
print("Identical configurations:", len(wide) - len(different))

print("\n=== CONFIGURATIONS WITH DIFFERENCES ===")

if len(different):
    print(different[
        keys + [
            "vulnerable_cortex-m3",
            "vulnerable_cortex-m4",
            "total_cortex-m3",
            "total_cortex-m4",
            "percentage_difference"
        ]
    ].to_string(index=False))
else:
    print("No differences found.")

print("\nGenerated comparison files:")
print("core_comparison_means.csv")
print("core_comparison_points.csv")
print("core_comparison_by_function.csv")
