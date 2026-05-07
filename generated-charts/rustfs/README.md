# RustFS Helm Chart Wrapper

This is a wrapper chart for the official RustFS Helm chart with custom templates for our specific use cases.

## Structure

This chart follows the same pattern as the traefik chart:

```
rustfs/
├── chart/                      # Official RustFS chart (downloaded via Makefile)
│   ├── Chart.yaml
│   ├── templates/
│   └── values.yaml
├── templates/                  # Custom templates only
│   └── post-sync-bucket-creation.yaml
├── Chart.yaml                  # Wrapper chart definition
├── Makefile                    # Update script for official chart
├── values.yaml                 # Default values (rustfs: + custom configs)
└── values.added.yaml          # Environment-specific overrides
```

### Key Concepts

- **Official Chart**: Located in `chart/` directory, downloaded via `make update-version`
- **Custom Templates**: Located in `templates/` directory, not part of official chart
- **Values Structure**: Official chart values are nested under `rustfs:` key, custom values at root level

## Custom Templates

### Post-Sync Bucket Creation Job

**File**: `templates/post-sync-bucket-creation.yaml`

This ArgoCD post-sync hook creates S3 buckets automatically after the RustFS deployment is synced.

#### Configuration

Enable the post-sync job in your `values.added.yaml`:

```yaml
postSync:
  enabled: true
  image: "minio/mc:latest"
  minioAlias: "s3"
  minioEndpoint: "http://rustfs-svc:9000"
  minioRegion: "us-east-1"
  secretName: "s3-api-storage-credentials"
  accessKeyField: "RUSTFS_ACCESS_KEY"
  secretKeyField: "RUSTFS_SECRET_KEY"
  
  buckets:
    - name: argo-artifacts
      region: us-east-1
    - name: another-bucket
      region: us-west-2
```

#### How It Works

1. Runs as an ArgoCD PostSync hook after the main deployment
2. Configures MinIO client with credentials from the specified secret
3. For each bucket in the list:
   - Checks if the bucket exists
   - Creates it if it doesn't exist
   - Skips creation if it already exists
4. Job is automatically deleted before the next sync (BeforeHookCreation policy)
5. Job pods are cleaned up after 300 seconds (ttlSecondsAfterFinished)

## Updating the Official Chart

When updating to a new version of the official RustFS chart:

```bash
make update-version
```

This will:
1. Remove old `chart/` directory
2. Download the latest version from the RustFS Helm repository
3. Place it in the `chart/` directory
4. Custom templates in `templates/` are preserved

## Values Configuration

### Official Chart Values

All official RustFS chart values must be nested under the `rustfs:` key:

```yaml
rustfs:
  mode:
    standalone:
      enabled: true
  secret:
    existingSecret: "s3-api-storage-credentials"
  storageclass:
    dataStorageSize: 10Gi
```

### Custom Values

Custom configuration for our templates goes at the root level:

```yaml
postSync:
  enabled: true
  buckets:
    - name: argo-artifacts
      region: us-east-1
```

## Installation

```bash
# Update dependencies (downloads official chart)
helm dependency update

# Install with custom values
helm upgrade --install rustfs . -f values.added.yaml

# Or with ArgoCD (automatic)
# ArgoCD will run helm dependency update automatically
```

## Testing

### Test the Post-Sync Job

```bash
# Check the job status
kubectl get jobs -l app=rustfs-bucket-creation

# View job logs
kubectl logs -l app=mc-client

# Verify buckets were created
kubectl exec -it <rustfs-pod> -- mc ls s3/
```

### Test Locally Without ArgoCD

```bash
# Install the chart
helm upgrade --install rustfs . -f values.added.yaml

# Manually create the post-sync job
helm template rustfs . -f values.added.yaml -s templates/post-sync-bucket-creation.yaml | kubectl apply -f -
```

## Troubleshooting

### Job Fails to Create Bucket

Check the job logs:
```bash
kubectl logs -l app=mc-client
```

Common issues:
- Incorrect credentials in the secret
- RustFS service not ready yet (job will retry up to 3 times)
- Network connectivity issues

### Secret Not Found

Ensure the secret exists:
```bash
kubectl get secret s3-api-storage-credentials
```

The secret should contain:
- `RUSTFS_ACCESS_KEY`
- `RUSTFS_SECRET_KEY`

### Chart Dependency Issues

If you see errors about missing dependencies:
```bash
helm dependency update
```

This downloads the official chart into the `charts/` directory (Helm convention).

## Comparison with Traefik Pattern

This chart follows the exact same pattern as the traefik chart:

| Aspect | Traefik | RustFS |
|--------|---------|--------|
| Official chart location | `chart/` | `chart/` |
| Custom templates | `templates/` | `templates/` |
| Values structure | `traefik:` + custom | `rustfs:` + custom |
| Update command | `make update-version` | `make update-version` |
| Chart dependency | `file://./chart` | `file://./chart` |

## Adding More Custom Templates

To add more custom templates:

1. Create a new file in `templates/` directory
2. Add configuration in `values.yaml` at root level (not under `rustfs:`)
3. Update this README with documentation
4. Custom templates are automatically preserved during chart updates
