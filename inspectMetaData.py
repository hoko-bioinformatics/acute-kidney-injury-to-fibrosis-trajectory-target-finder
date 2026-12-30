import scanpy as sc

adata = sc.read_h5ad("GSE164647.h5ad")

# Check gene symbol column in adata.var
print("var columns:", adata.var.columns.tolist())
print(adata.var.head(3))

# Check category labels in the metadata columns
for col in ['cell', 'Comparison', 'repair', 'transition', 'transition2']:
    print(f"\n--- {col} ---")
    print(adata.obs[col].value_counts(dropna=False))
