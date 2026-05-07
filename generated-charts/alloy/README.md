# Loki

The following steps can be used to setup Loki and have kubernetes pod logs sent to Loki using Alloy. Configuration was taken from and inspired by [this guide](https://grafana.com/docs/loki/latest/setup/install/helm/deployment-guides/aws/).

The default configuration was modified to not use S3 and to retain logs only in persistent volume storage.

## Install

Install the Loki helm chart:

```sh
helm upgrade --wait --values helm/values-loki.yaml loki grafana/loki -n asset-solutions
```

## Alloy

Install Alloy to send logs to Loki:

```sh
helm upgrade --wait --values helm/values-alloy.yaml --namespace asset-solutions alloy grafana/alloy
```
