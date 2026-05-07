VERSION := 1.28.3

# To use, update value of VERSION
# Update the helm repo URL below with the actual istio helm repository URL
update-version:
	rm -rf cni templates Chart.yaml values.yaml README.md
	helm repo add istio https://istio-release.storage.googleapis.com/charts || true
	helm repo update istio
	helm pull istio/cni --version ${VERSION} --untar
	cp -r cni/* .
	rm -rf cni
