VERSION := 1.28.3

# To use, update value of VERSION
# Update the helm repo URL below with the actual istio helm repository URL
update-version:
	rm -rf istiod templates Chart.yaml values.yaml README.md
	helm repo add istio https://istio-release.storage.googleapis.com/charts || true
	helm repo update istio || true
	helm pull istio/istiod --version ${VERSION} --untar
	cp -r istiod/* .
	rm -rf istiod
