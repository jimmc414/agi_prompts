# Databricks notebook source
# MAGIC %md
# MAGIC # Databricks Learning Sandbox: 05 - MLflow Basics
# MAGIC
# MAGIC MLflow is an open-source platform for managing the ML lifecycle.
# MAGIC
# MAGIC ## What You'll Learn
# MAGIC - MLflow components (Tracking, Projects, Models, Registry)
# MAGIC - Logging experiments and parameters
# MAGIC - Model versioning and deployment
# MAGIC - Model serving

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 1: MLflow Components
# MAGIC
# MAGIC | Component | Purpose |
# MAGIC |-----------|---------|
# MAGIC | **Tracking** | Log parameters, metrics, artifacts, code |
# MAGIC | **Projects** | Package code for reproducible runs |
# MAGIC | **Models** | Standard format for packaging models |
# MAGIC | **Registry** | Centralized model store with versioning |

# COMMAND ----------

import mlflow
import mlflow.sklearn
from mlflow.models import infer_signature

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

print(f"MLflow version: {mlflow.__version__}")
print(f"Tracking URI: {mlflow.get_tracking_uri()}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 2: Create Sample Dataset

# COMMAND ----------

# Create a sample classification dataset
from sklearn.datasets import make_classification

X, y = make_classification(
    n_samples=1000,
    n_features=10,
    n_informative=5,
    n_redundant=2,
    n_classes=2,
    random_state=42
)

# Create feature names
feature_names = [f"feature_{i}" for i in range(10)]
df = pd.DataFrame(X, columns=feature_names)
df['target'] = y

# Split data
X_train, X_test, y_train, y_test = train_test_split(
    df[feature_names], df['target'],
    test_size=0.2, random_state=42
)

print(f"Training samples: {len(X_train)}")
print(f"Test samples: {len(X_test)}")
display(df.head())

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 3: MLflow Tracking - Basic Logging

# COMMAND ----------

# Set experiment name
mlflow.set_experiment("/Users/learning/ml_experiments")

# Basic experiment logging
with mlflow.start_run(run_name="basic_random_forest"):
    # Define parameters
    n_estimators = 100
    max_depth = 10

    # Log parameters
    mlflow.log_param("n_estimators", n_estimators)
    mlflow.log_param("max_depth", max_depth)
    mlflow.log_param("model_type", "RandomForestClassifier")

    # Train model
    model = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=42
    )
    model.fit(X_train, y_train)

    # Make predictions
    y_pred = model.predict(X_test)

    # Calculate metrics
    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred)
    recall = recall_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred)

    # Log metrics
    mlflow.log_metric("accuracy", accuracy)
    mlflow.log_metric("precision", precision)
    mlflow.log_metric("recall", recall)
    mlflow.log_metric("f1_score", f1)

    # Log model
    signature = infer_signature(X_train, y_pred)
    mlflow.sklearn.log_model(
        model,
        "random_forest_model",
        signature=signature
    )

    print(f"Accuracy: {accuracy:.4f}")
    print(f"F1 Score: {f1:.4f}")
    print(f"Run ID: {mlflow.active_run().info.run_id}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 4: Experiment Comparison - Multiple Runs

# COMMAND ----------

# Run multiple experiments with different hyperparameters
hyperparameter_configs = [
    {"n_estimators": 50, "max_depth": 5},
    {"n_estimators": 100, "max_depth": 10},
    {"n_estimators": 200, "max_depth": 15},
    {"n_estimators": 100, "max_depth": None},  # No max depth
]

for config in hyperparameter_configs:
    with mlflow.start_run(run_name=f"rf_est{config['n_estimators']}_depth{config['max_depth']}"):
        # Log parameters
        mlflow.log_params(config)

        # Train model
        model = RandomForestClassifier(
            n_estimators=config['n_estimators'],
            max_depth=config['max_depth'],
            random_state=42
        )
        model.fit(X_train, y_train)

        # Evaluate
        y_pred = model.predict(X_test)
        metrics = {
            "accuracy": accuracy_score(y_test, y_pred),
            "precision": precision_score(y_test, y_pred),
            "recall": recall_score(y_test, y_pred),
            "f1_score": f1_score(y_test, y_pred)
        }

        # Log metrics
        mlflow.log_metrics(metrics)

        # Log model
        mlflow.sklearn.log_model(model, "model")

        print(f"Config: {config}")
        print(f"  Accuracy: {metrics['accuracy']:.4f}, F1: {metrics['f1_score']:.4f}\n")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 5: View Experiments
# MAGIC
# MAGIC ### Via UI:
# MAGIC 1. Click **Experiments** in the left sidebar
# MAGIC 2. Select your experiment
# MAGIC 3. Compare runs, view metrics, download artifacts
# MAGIC
# MAGIC ### Via Code:

# COMMAND ----------

# Search runs programmatically
experiment = mlflow.get_experiment_by_name("/Users/learning/ml_experiments")

if experiment:
    runs_df = mlflow.search_runs(
        experiment_ids=[experiment.experiment_id],
        order_by=["metrics.f1_score DESC"]
    )

    print("All runs (sorted by F1 score):")
    display(runs_df[['run_id', 'params.n_estimators', 'params.max_depth',
                     'metrics.accuracy', 'metrics.f1_score']])

# COMMAND ----------

# Get the best run
best_run = runs_df.iloc[0]
print(f"Best Run ID: {best_run['run_id']}")
print(f"Best F1 Score: {best_run['metrics.f1_score']:.4f}")
print(f"Best Parameters:")
print(f"  n_estimators: {best_run['params.n_estimators']}")
print(f"  max_depth: {best_run['params.max_depth']}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 6: Model Registry

# COMMAND ----------

# Register the best model
model_name = "customer_churn_predictor"
best_run_id = best_run['run_id']

# Register model
model_uri = f"runs:/{best_run_id}/model"
registered_model = mlflow.register_model(model_uri, model_name)

print(f"Registered model: {registered_model.name}")
print(f"Version: {registered_model.version}")

# COMMAND ----------

# Transition model to different stages
from mlflow.tracking import MlflowClient

client = MlflowClient()

# Transition to Staging
client.transition_model_version_stage(
    name=model_name,
    version=registered_model.version,
    stage="Staging"
)

print(f"Model {model_name} version {registered_model.version} moved to Staging")

# COMMAND ----------

# List all model versions
model_versions = client.search_model_versions(f"name='{model_name}'")

for mv in model_versions:
    print(f"Version: {mv.version}")
    print(f"  Stage: {mv.current_stage}")
    print(f"  Status: {mv.status}")
    print(f"  Run ID: {mv.run_id}")
    print()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 7: Load and Use Models

# COMMAND ----------

# Load model from registry by version
model_v1 = mlflow.sklearn.load_model(f"models:/{model_name}/1")

# Load model from registry by stage
# model_staging = mlflow.sklearn.load_model(f"models:/{model_name}/Staging")

# Make predictions with loaded model
predictions = model_v1.predict(X_test[:5])
print("Predictions:", predictions)

# COMMAND ----------

# Load as PyFunc (generic interface)
pyfunc_model = mlflow.pyfunc.load_model(f"models:/{model_name}/1")

# Predict on DataFrame
test_df = X_test.head(5)
predictions_df = pyfunc_model.predict(test_df)
print("PyFunc Predictions:", predictions_df)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 8: Model Serving (Databricks Model Serving)
# MAGIC
# MAGIC ### Enable Model Serving:
# MAGIC 1. Go to **Serving** in the left sidebar
# MAGIC 2. Click **Create serving endpoint**
# MAGIC 3. Select your registered model and version
# MAGIC 4. Configure compute (CPU/GPU, scaling)
# MAGIC 5. Click **Create**
# MAGIC
# MAGIC ### Query the Endpoint:
# MAGIC ```python
# MAGIC import requests
# MAGIC import json
# MAGIC
# MAGIC url = "https://<workspace>/serving-endpoints/<endpoint-name>/invocations"
# MAGIC headers = {
# MAGIC     "Authorization": f"Bearer {token}",
# MAGIC     "Content-Type": "application/json"
# MAGIC }
# MAGIC data = {
# MAGIC     "dataframe_records": [
# MAGIC         {"feature_0": 0.5, "feature_1": 1.2, ...}
# MAGIC     ]
# MAGIC }
# MAGIC response = requests.post(url, headers=headers, json=data)
# MAGIC predictions = response.json()
# MAGIC ```

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 9: Logging Artifacts

# COMMAND ----------

import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, ConfusionMatrixDisplay

# Create and log a confusion matrix plot
with mlflow.start_run(run_name="with_artifacts"):
    # Train a model
    model = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    # Log metrics
    mlflow.log_metrics({
        "accuracy": accuracy_score(y_test, y_pred),
        "f1_score": f1_score(y_test, y_pred)
    })

    # Create confusion matrix plot
    cm = confusion_matrix(y_test, y_pred)
    fig, ax = plt.subplots(figsize=(8, 6))
    disp = ConfusionMatrixDisplay(confusion_matrix=cm)
    disp.plot(ax=ax)
    plt.title("Confusion Matrix")

    # Save plot and log as artifact
    plt.savefig("/tmp/confusion_matrix.png")
    mlflow.log_artifact("/tmp/confusion_matrix.png", "plots")

    # Log feature importances as JSON
    import json
    feature_importance = dict(zip(feature_names, model.feature_importances_))
    with open("/tmp/feature_importance.json", "w") as f:
        json.dump(feature_importance, f, indent=2)
    mlflow.log_artifact("/tmp/feature_importance.json", "metrics")

    # Log the model
    mlflow.sklearn.log_model(model, "model")

    print("Artifacts logged successfully!")

plt.show()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Part 10: AutoML (Databricks AutoML)
# MAGIC
# MAGIC Databricks AutoML automatically:
# MAGIC - Preprocesses data
# MAGIC - Tries multiple algorithms
# MAGIC - Performs hyperparameter tuning
# MAGIC - Logs all experiments to MLflow
# MAGIC
# MAGIC ### Using AutoML:
# MAGIC 1. Go to **Experiments** > **AutoML**
# MAGIC 2. Select your table/DataFrame
# MAGIC 3. Choose target column
# MAGIC 4. Select problem type (classification/regression)
# MAGIC 5. Click **Start AutoML**

# COMMAND ----------

# AutoML via Python API
from databricks import automl

# Create a Spark DataFrame
spark_df = spark.createDataFrame(df)

# Run AutoML classification
# summary = automl.classify(
#     dataset=spark_df,
#     target_col="target",
#     primary_metric="f1",
#     timeout_minutes=10,
#     max_trials=10
# )

# print(f"Best trial: {summary.best_trial}")
# print(f"Best F1: {summary.best_trial.metrics['f1']}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Exercises

# COMMAND ----------

# EXERCISE 1: Create an experiment that tests different classifiers
# - LogisticRegression
# - RandomForestClassifier
# - GradientBoostingClassifier
# Log parameters, metrics, and models for each
# Your code here:



# COMMAND ----------

# EXERCISE 2: Find the best performing model from your experiments
# Register it to the Model Registry
# Transition it to "Production" stage
# Your code here:



# COMMAND ----------

# EXERCISE 3: Load the Production model and create a function
# that takes a DataFrame and returns predictions
# Your code here:



# COMMAND ----------

# MAGIC %md
# MAGIC ## Summary
# MAGIC
# MAGIC You've learned:
# MAGIC - ✅ MLflow components and architecture
# MAGIC - ✅ Logging parameters, metrics, and artifacts
# MAGIC - ✅ Running multiple experiments and comparing results
# MAGIC - ✅ Model Registry for versioning and lifecycle
# MAGIC - ✅ Loading models for inference
# MAGIC - ✅ Model serving concepts
# MAGIC - ✅ Databricks AutoML basics
# MAGIC
# MAGIC **Congratulations!** You've completed the Databricks learning path!

# COMMAND ----------

# Cleanup (optional)
# mlflow.delete_experiment(experiment.experiment_id)
