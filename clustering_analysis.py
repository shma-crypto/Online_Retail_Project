
from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, adjusted_rand_score
from sklearn.decomposition import PCA


# --------------------------------------------------
# 1. НАСТРОЙКА ПУТЕЙ
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"

RFM_PATH = RESULTS_DIR / "RFM_Analysis.csv"


# --------------------------------------------------
# 2. ЗАГРУЗКА ДАННЫХ
# --------------------------------------------------

if not RFM_PATH.exists():
    raise FileNotFoundError(f"Файл не найден: {RFM_PATH}")

rfm = pd.read_csv(RFM_PATH)

print("-" * 60)
print("ЭТАП 1. Загрузка RFM-данных")
print("-" * 60)

print("\nРазмер набора данных:")
print(rfm.shape)

print("\nПервые пять строк:")
print(rfm.head())

print("\nНазвания столбцов:")
print(rfm.columns.tolist())

print("\nТипы данных:")
print(rfm.dtypes)

print("\nКоличество пропусков:")
print(rfm.isna().sum())

print("\nКоличество полных дубликатов:")
print(rfm.duplicated().sum())


# --------------------------------------------------
# 3. ПЕРВИЧНЫЙ АНАЛИЗ RFM-ПРИЗНАКОВ
# --------------------------------------------------

features = ["Recency", "Frequency", "Monetary"]

rfm_features = rfm[features].copy()

print("\n" + "-" * 60)
print("ЭТАП 2. Анализ RFM-признаков")
print("-" * 60)

print("\nОписательная статистика:")
print(rfm_features.describe().round(2))

print("\nКоэффициенты асимметрии:")
print(rfm_features.skew().round(3))

print("\nКоличество нулевых значений:")
print((rfm_features == 0).sum())

print("\nКоличество отрицательных значений:")
print((rfm_features < 0).sum())

print("\nКвантили признаков:")
print(
    rfm_features.quantile(
        [0.25, 0.50, 0.75, 0.90, 0.95, 0.99]
    ).round(2)
)


# --------------------------------------------------
# 4. ВЫЯВЛЕНИЕ ПОТЕНЦИАЛЬНЫХ ВЫБРОСОВ МЕТОДОМ IQR
# --------------------------------------------------

print("\n" + "-" * 60)
print("ЭТАП 3. Анализ выбросов методом IQR")
print("-" * 60)

for column in features:
    Q1 = rfm_features[column].quantile(0.25)
    Q3 = rfm_features[column].quantile(0.75)

    IQR = Q3 - Q1

    lower_bound = Q1 - 1.5 * IQR
    upper_bound = Q3 + 1.5 * IQR

    outliers = rfm_features[
        (rfm_features[column] < lower_bound) |
        (rfm_features[column] > upper_bound)
    ]

    print(f"\nПризнак: {column}")
    print(f"Q1: {Q1:.2f}")
    print(f"Q3: {Q3:.2f}")
    print(f"IQR: {IQR:.2f}")
    print(f"Нижняя граница: {lower_bound:.2f}")
    print(f"Верхняя граница: {upper_bound:.2f}")
    print(f"Количество потенциальных выбросов: {len(outliers)}")
    print(
        f"Доля потенциальных выбросов: "
        f"{len(outliers) / len(rfm_features) * 100:.2f}%"
    )


# Этап 3.2. Логарифмическое преобразование признаков

rfm_log = np.log1p(rfm_features)

print("\nАсимметрия распределений после log1p:")
print(rfm_log.skew().round(3))

print("\nОписательная статистика после log1p:")
print(rfm_log.describe().round(3))


# Этап 3.3. Стандартизация признаков

scaler = StandardScaler()

rfm_scaled = scaler.fit_transform(rfm_log)

rfm_scaled = pd.DataFrame(
    rfm_scaled,
    columns=features,
    index=rfm_log.index
)

print("\nСредние значения после стандартизации:")
print(rfm_scaled.mean().round(3))

print("\nСтандартные отклонения после стандартизации:")
print(rfm_scaled.std().round(3))

print("\nПервые пять строк стандартизированных данных:")
print(rfm_scaled.head())


# --------------------------------------------------
# 5. ЭТАП 4. ВЫБОР ОПТИМАЛЬНОГО КОЛИЧЕСТВА КЛАСТЕРОВ
# МЕТОД ЛОКТЯ (ELBOW METHOD)
# --------------------------------------------------

inertia_values = []
k_values = range(1, 11)

for k in k_values:
    kmeans = KMeans(
        n_clusters=k,
        random_state=42,
        n_init=10
    )

    kmeans.fit(rfm_scaled)
    inertia_values.append(kmeans.inertia_)

print("\nЗначения Inertia для метода локтя:")

for k, inertia in zip(k_values, inertia_values):
    print(f"K = {k}: Inertia = {inertia:.2f}")

plot_dir = RESULTS_DIR / "plots"
plot_dir.mkdir(parents=True, exist_ok=True)

plt.figure(figsize=(9, 5))
plt.plot(k_values, inertia_values, marker="o")
plt.xlabel("Количество кластеров (K)")
plt.ylabel("Inertia")
plt.title("Метод локтя для выбора количества кластеров")
plt.xticks(list(k_values))
plt.grid(True)
plt.tight_layout()

plt.savefig(
    plot_dir / "elbow_method.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()
plt.close()


# --------------------------------------------------
# 5.2. ОЦЕНКА КОЛИЧЕСТВА КЛАСТЕРОВ
# МЕТОД SILHOUETTE SCORE
# --------------------------------------------------

silhouette_values = []
k_values_silhouette = range(2, 11)

print("\nЗначения Silhouette Score:")

for k in k_values_silhouette:
    kmeans = KMeans(
        n_clusters=k,
        random_state=42,
        n_init=10
    )

    labels = kmeans.fit_predict(rfm_scaled)

    score = silhouette_score(rfm_scaled, labels)
    silhouette_values.append(score)

    print(f"K = {k}: Silhouette Score = {score:.4f}")


# График Silhouette Score

plt.figure(figsize=(9, 5))
plt.plot(
    list(k_values_silhouette),
    silhouette_values,
    marker="o"
)

plt.xlabel("Количество кластеров (K)")
plt.ylabel("Silhouette Score")
plt.title("Выбор количества кластеров методом Silhouette Score")
plt.xticks(list(k_values_silhouette))
plt.grid(True)
plt.tight_layout()

plt.savefig(
    plot_dir / "silhouette_score.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()
plt.close()


# --------------------------------------------------
# 6. ЭТАП 5. СРАВНЕНИЕ ВАРИАНТОВ КЛАСТЕРИЗАЦИИ K=2 И K=3
# --------------------------------------------------

for k in [2, 3]:
    print("\n" + "-" * 60)
    print(f"Кластеризация при K = {k}")
    print("-" * 60)

    model = KMeans(
        n_clusters=k,
        random_state=42,
        n_init=10
    )

    labels = model.fit_predict(rfm_scaled)

    # Добавляем номера кластеров к исходным RFM-признакам
    cluster_data = rfm_features.copy()
    cluster_data["Cluster"] = labels

    print("\nКоличество клиентов в каждом кластере:")
    print(cluster_data["Cluster"].value_counts().sort_index())

    print("\nСредние значения RFM-признаков по кластерам:")
    print(
        cluster_data.groupby("Cluster")[features]
        .mean()
        .round(2)
    )

    print("\nМедианные значения RFM-признаков по кластерам:")
    print(
        cluster_data.groupby("Cluster")[features]
        .median()
        .round(2)
    )


# --------------------------------------------------
# 7. ЭТАП 6. ПРОВЕРКА УСТОЙЧИВОСТИ КЛАСТЕРИЗАЦИИ ПРИ K=3
# --------------------------------------------------

random_states = [0, 1, 7, 21, 42, 100]

reference_model = KMeans(
    n_clusters=3,
    random_state=42,
    n_init=10
)

reference_labels = reference_model.fit_predict(rfm_scaled)

print("\nПроверка устойчивости модели K-Means (K=3):")

stability_scores = []

for seed in random_states:
    model = KMeans(
        n_clusters=3,
        random_state=seed,
        n_init=10
    )

    labels = model.fit_predict(rfm_scaled)

    ari = adjusted_rand_score(reference_labels, labels)
    stability_scores.append(ari)

    print(f"Random state = {seed}: ARI = {ari:.4f}")

print(
    "\nСреднее значение ARI:",
    round(np.mean(stability_scores), 4)
)


# --------------------------------------------------
# 8. ЭТАП 7. ОБУЧЕНИЕ ИТОГОВОЙ МОДЕЛИ K-MEANS
# --------------------------------------------------

final_kmeans = KMeans(
    n_clusters=3,
    random_state=42,
    n_init=10
)

final_labels = final_kmeans.fit_predict(rfm_scaled)

# Добавляем номера кластеров к исходным данным
final_data = rfm.copy()
final_data["Cluster"] = final_labels

print("\nИтоговое распределение клиентов по кластерам:")
print(final_data["Cluster"].value_counts().sort_index())


# Сохраняем итоговую таблицу с кластерами

output_path = RESULTS_DIR / "KMeans_3_Clusters.csv"

final_data.to_csv(output_path, index=False)

print(f"\nИтоговая таблица сохранена: {output_path}")


# --------------------------------------------------
# 9. ЭТАП 8. ИНТЕРПРЕТАЦИЯ ЦЕНТРОИДОВ КЛАСТЕРОВ
# --------------------------------------------------

# Возвращаем центры кластеров к масштабу после log1p

centers_log = scaler.inverse_transform(
    final_kmeans.cluster_centers_
)

# Возвращаем исходный масштаб RFM-признаков

centers_original = np.expm1(centers_log)

centers_df = pd.DataFrame(
    centers_original,
    columns=features
)

print("\nЦентры кластеров в исходных единицах измерения:")
print(centers_df.round(2))


# --------------------------------------------------
# 10. ЭТАП 9. ВИЗУАЛИЗАЦИЯ КЛАСТЕРОВ С ПОМОЩЬЮ PCA
# --------------------------------------------------

pca = PCA(n_components=2)

pca_result = pca.fit_transform(rfm_scaled)

pca_data = pd.DataFrame(
    pca_result,
    columns=["PC1", "PC2"]
)

pca_data["Cluster"] = final_labels

print("\nДоля объяснённой дисперсии компонентами PCA:")
print(pca.explained_variance_ratio_.round(4))

print(
    "Общая объяснённая дисперсия:",
    round(pca.explained_variance_ratio_.sum(), 4)
)

plt.figure(figsize=(10, 7))

for cluster in sorted(pca_data["Cluster"].unique()):
    subset = pca_data[pca_data["Cluster"] == cluster]

    plt.scatter(
        subset["PC1"],
        subset["PC2"],
        label=f"Кластер {cluster}",
        alpha=0.5,
        s=15
    )

plt.xlabel("Главная компонента 1 (PC1)")
plt.ylabel("Главная компонента 2 (PC2)")
plt.title("Визуализация клиентских кластеров методом PCA")
plt.legend()
plt.grid(True)
plt.tight_layout()

plt.savefig(
    plot_dir / "pca_clusters.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()
plt.close()


# --------------------------------------------------
# 11. ЭТАП 10. СРАВНЕНИЕ КЛАСТЕРОВ С ПРЕЖНИМИ RFM-СЕГМЕНТАМИ
# --------------------------------------------------

print("\n" + "-" * 60)
print("ЭТАП 10. Сравнение кластеров с прежними RFM-сегментами")
print("-" * 60)

if "Segment" in final_data.columns:

    # Количество клиентов по сочетанию кластера и RFM-сегмента

    cluster_rfm_comparison = pd.crosstab(
        final_data["Cluster"],
        final_data["Segment"]
    )

    print("\nСравнение кластеров K-Means с прежними RFM-сегментами:")
    print(cluster_rfm_comparison)

    # Процентное распределение RFM-сегментов внутри каждого кластера

    cluster_rfm_percent = pd.crosstab(
        final_data["Cluster"],
        final_data["Segment"],
        normalize="index"
    ) * 100

    print("\nПроцентное распределение RFM-сегментов внутри кластеров:")
    print(cluster_rfm_percent.round(2))

    # Сохранение таблиц сравнения

    comparison_path = RESULTS_DIR / "Cluster_RFM_Comparison.csv"

    percent_path = RESULTS_DIR / "Cluster_RFM_Comparison_Percent.csv"

    cluster_rfm_comparison.to_csv(comparison_path)
    cluster_rfm_percent.to_csv(percent_path)

    print("\nТаблица сравнения сохранена:")
    print(comparison_path)

    print("\nПроцентная таблица сравнения сохранена:")
    print(percent_path)

else:
    print(
        "\nСтолбец Segment отсутствует в исходном RFM-файле. "
        "Сравнение с прежними RFM-сегментами невозможно."
    )


# --------------------------------------------------
# ЗАВЕРШЕНИЕ АНАЛИЗА
# --------------------------------------------------

print("\n" + "-" * 60)
print("АНАЛИЗ КЛАСТЕРИЗАЦИИ ЗАВЕРШЁН")
print("-" * 60)

print("\nПОЛНАЯ ТАБЛИЦА СРАВНЕНИЯ:")
print(cluster_rfm_comparison.to_string())

print("\nПОЛНАЯ ПРОЦЕНТНАЯ ТАБЛИЦА:")
print(cluster_rfm_percent.round(2).to_string())