{{/*
Expand the name of the chart.
*/}}
{{- define "cmp-helm-chart.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
We truncate at 63 chars because some Kubernetes name fields are limited to this (by the DNS naming spec).
If release name contains chart name it will be used as a full name.
*/}}
{{- define "cmp-helm-chart.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart name and version as used by the chart label.
*/}}
{{- define "cmp-helm-chart.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "cmp-helm-chart.labels" -}}
helm.sh/chart: {{ include "cmp-helm-chart.chart" . }}
{{ include "cmp-helm-chart.selectorLabels" . }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/*
Selector labels
*/}}
{{- define "cmp-helm-chart.selectorLabels" -}}
app.kubernetes.io/name: {{ include "cmp-helm-chart.fullname" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
creator-services-app: asset-solutions
{{- if .Values.azureWorkloadIdentity.enabled }}
azure.workload.identity/use: "true"
{{- end }}
{{- end }}

{{/*
Create the name of the service account to use
*/}}
{{- define "cmp-helm-chart.serviceAccountName" -}}
{{- if .Values.serviceAccount.create }}
{{- default (include "cmp-helm-chart.fullname" .) .Values.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.serviceAccount.name }}
{{- end }}
{{- end }}

{{/*
Image
*/}}
{{- define "cmp-helm-chart.image" -}}
"{{ required "image.repository must be provided" .Values.image.repository }}:{{ tpl .Values.image.tag . | default .Chart.AppVersion }}"
{{- end }}

{{/*
Image pull policy
*/}}
{{- define "cmp-helm-chart.imagePullPolicy" -}}
{{- with .Values.image.pullPolicy }}
{{- if not (or (eq . "IfNotPresent") (eq . "Always") (eq . "Never")) -}}
  {{- fail "image.pullPolicy must be one of the following values: IfNotPresent, Always, Never" }}
{{- end }}
{{- end }}
{{- required "image.pullPolicy must be provided" .Values.image.pullPolicy }}
{{- end }}


{{/*
Validates Cloud Provider
*/}}
{{- define "cmp-helm-chart.validateCloudProvider" -}}
{{- with .Values.cloudProvider }}
  {{- if not (or (eq . "azure") (eq . "gcp") (eq . "aws")) -}}
    {{- fail "cloudProvider must be one of the following values: azure, gcp, aws" }}
  {{- end }}
{{- end }}
{{- end }}
