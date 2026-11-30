import pandas as pd, matplotlib.pyplot as plt
df = pd.DataFrame({
 "Tree":["1026","1045","1027","1028","1031","1035","1036","1042","1048","1040","1049","1029"],
 "Chave":[11.17,0.54,4.08,0.36,6.07,0.71,0.96,0.70,29.37,2.17,0.76,0.42],
 "Species":[11.96,0.76,7.94,0.47,7.44,0.84,1.00,1.11,31.30,2.67,3.88,2.44]})
ax = df.plot(x="Tree", kind="bar", figsize=(9,4), width=0.8)
ax.set_xlabel("Tree ID"); ax.set_ylabel("Above-ground biomass (kg)")
ax.legend(["Chave generic","Species-specific"])
plt.tight_layout(); plt.savefig("part1_plot.png", dpi=200)
