# Elasticsearch ECK Chart

This Helm chart deploys an Elasticsearch cluster using the Elastic Cloud on Kubernetes (ECK) operator.

## Prerequisites

- Kubernetes 1.21+
- ECK Operator installed (see `common/helm/elasticsearch-eck-operator`)

## Installation

```bash
helm install my-elasticsearch ./common/helm/elasticsearch-eck -n <namespace>
```

## Configuration

The chart supports configuration through `values.yaml` and `values.added.yaml`. Key configuration options:

### Node Sets

The chart uses `nodeSets` to define groups of Elasticsearch nodes. Each nodeSet can have:
- `name`: Name of the node set
- `count`: Number of nodes in the set
- `config`: Elasticsearch configuration (node.roles, security settings, etc.)
- `podTemplate`: Pod template customization (resources, security context, affinity, etc.)
- `volumeClaimTemplates`: Persistent volume claims for data storage

### Example Configuration

```yaml
nodeSets:
  - name: "default"
    count: 3
    config:
      node.roles:
        - master
        - data
        - ingest
      xpack.security.enabled: "false"
    podTemplate:
      spec:
        containers:
          - name: "elasticsearch"
            resources:
              requests:
                cpu: "1000m"
                memory: "2Gi"
              limits:
                cpu: "1000m"
                memory: "2Gi"
    volumeClaimTemplates:
      - metadata:
          name: "elasticsearch-data"
        spec:
          accessModes:
            - "ReadWriteOnce"
          resources:
            requests:
              storage: "30Gi"
```

## Migration from Traditional Elasticsearch Chart

This chart is designed to be similar to the existing `aws/applications/elasticsearch` chart but uses ECK operator instead of direct StatefulSet management.

Key differences:
- Uses `nodeSets` instead of `nodeGroup` and `roles`
- Configuration is done through `config` section in nodeSets
- Pod customization is done through `podTemplate` in nodeSets
- TLS/security is managed through `http.tls` section

## Values Reference

See `values.yaml` for all available configuration options.

## Notes

- The ECK operator must be installed before deploying this chart
- The operator will automatically manage the Elasticsearch cluster lifecycle
- Security is disabled by default (matching the existing chart configuration)
- The chart creates an Elasticsearch custom resource that the operator will reconcile

