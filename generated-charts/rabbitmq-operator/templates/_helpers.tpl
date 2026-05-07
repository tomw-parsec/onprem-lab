{{/*
Expand the name of the chart.
*/}}
{{- define "rabbitmq-cluster-operator.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
We truncate at 63 chars because some Kubernetes name fields are limited to this (by the DNS naming spec).
If release name contains chart name it will be used as a full name.
*/}}
{{- define "rabbitmq-cluster-operator.fullname" -}}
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
{{- define "rabbitmq-cluster-operator.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "rabbitmq-cluster-operator.labels" -}}
helm.sh/chart: {{ include "rabbitmq-cluster-operator.chart" . }}
{{ include "rabbitmq-cluster-operator.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- with .Values.commonLabels }}
{{ toYaml . }}
{{- end }}
{{- end }}

{{/*
Selector labels
*/}}
{{- define "rabbitmq-cluster-operator.selectorLabels" -}}
app.kubernetes.io/name: {{ include "rabbitmq-cluster-operator.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Create the name of the service account to use
*/}}
{{- define "rabbitmq-cluster-operator.serviceAccountName" -}}
{{- if .Values.clusterOperator.serviceAccount.create }}
{{- default (include "rabbitmq-cluster-operator.fullname" .) .Values.clusterOperator.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.clusterOperator.serviceAccount.name }}
{{- end }}
{{- end }}

{{/*
Create the namespace name
*/}}
{{- define "rabbitmq-cluster-operator.namespace" -}}
{{- .Release.Namespace }}
{{- end }}

{{/*
Messaging Topology Operator helper functions
*/}}

{{/*
Create a shorter fullname for messaging topology operator to avoid 63-character limit
*/}}
{{- define "rabbitmq-cluster-operator.messagingTopologyFullname" -}}
{{- if .Values.fullnameOverride }}
{{- printf "%s-mto" (.Values.fullnameOverride | trunc 59 | trimSuffix "-") }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- printf "%s-mto" (.Release.Name | trunc 59 | trimSuffix "-") }}
{{- else }}
{{- $fullname := printf "%s-%s" .Release.Name $name }}
{{- if gt (len $fullname) 59 }}
{{- printf "%s-mto" (.Release.Name | trunc 59 | trimSuffix "-") }}
{{- else }}
{{- printf "%s-mto" $fullname }}
{{- end }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create the name of the messaging topology operator service account to use
*/}}
{{- define "rabbitmq-cluster-operator.messagingTopologyServiceAccountName" -}}
{{- if .Values.messagingTopologyOperator.serviceAccount.create }}
{{- default "messaging-topology-operator" .Values.messagingTopologyOperator.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.messagingTopologyOperator.serviceAccount.name }}
{{- end }}
{{- end }}

{{/*
Messaging topology operator labels
*/}}
{{- define "rabbitmq-cluster-operator.messagingTopologyLabels" -}}
helm.sh/chart: {{ include "rabbitmq-cluster-operator.chart" . }}
app.kubernetes.io/name: messaging-topology-operator
app.kubernetes.io/instance: {{ .Release.Name }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- with .Values.messagingTopologyOperator.podLabels }}
{{ toYaml . }}
{{- end }}
{{- end }}

{{/*
Messaging topology operator selector labels
*/}}
{{- define "rabbitmq-cluster-operator.messagingTopologySelector" -}}
app.kubernetes.io/name: messaging-topology-operator
{{- end }}

{{/*
Messaging topology operator webhook helpers
*/}}
{{- define "rabbitmq-cluster-operator.messagingTopologyWebhookFullname" -}}
{{- printf "%s-webhook" (include "rabbitmq-cluster-operator.messagingTopologyFullname" .) }}
{{- end }}

{{/*
Messaging topology operator webhook secret name
*/}}
{{- define "rabbitmq-cluster-operator.messagingTopologyWebhookSecretName" -}}
{{- if .Values.messagingTopologyOperator.webhook.existingSecret }}
{{- .Values.messagingTopologyOperator.webhook.existingSecret }}
{{- else }}
{{- include "rabbitmq-cluster-operator.messagingTopologyWebhookFullname" . }}
{{- end }}
{{- end }}

{{/*
Helper function to lookup secrets or use defaults - simplified version
*/}}
{{- define "rabbitmq-cluster-operator.secretLookup" -}}
{{- $secretName := .secret }}
{{- $secretKey := .key }}
{{- $defaultValue := .defaultValue }}
{{- $context := .context }}
{{- if $context.Values.messagingTopologyOperator.webhook.existingSecret }}
{{- /* Use existing secret - return empty to let Kubernetes handle lookup */ -}}
{{- else }}
{{- $defaultValue | b64enc }}
{{- end }}
{{- end }}