"""Offline infrastructure layout checks. Does not deploy or contact a cluster."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import yaml


ROOT = Path(__file__).resolve().parents[2]
INFRA = ROOT / "infra"
ERRORS: list[str] = []
WARNINGS: list[str] = []


class UniqueKeyLoader(yaml.SafeLoader):
    """Reject duplicate mapping keys instead of silently overriding them."""


def construct_mapping(loader, node, deep=False):
    loader.flatten_mapping(node)
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise yaml.constructor.ConstructorError(
                None, None, f"duplicate mapping key: {key!r}", key_node.start_mark
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct_mapping
)


def display(path: Path) -> str:
    return str(path.relative_to(ROOT))


def parse_yaml(path: Path) -> list:
    try:
        return [item for item in yaml.load_all(
            path.read_text(encoding="utf-8-sig"), Loader=UniqueKeyLoader
        ) if item is not None]
    except (OSError, ValueError, yaml.YAMLError) as exc:
        # Avoid echoing complete config contents or values from a secrets template.
        ERRORS.append(f"{display(path)}: {type(exc).__name__}")
        return []


def require(path: Path) -> None:
    if not path.exists():
        ERRORS.append(f"missing expected path: {display(path)}")


def check_compose(path: Path, check_all_relative_mounts: bool) -> None:
    docs = parse_yaml(path)
    if len(docs) != 1 or not isinstance(docs[0], dict):
        ERRORS.append(f"{display(path)}: expected one Compose mapping")
        return
    services = docs[0].get("services", {})
    if not isinstance(services, dict) or not services:
        ERRORS.append(f"{display(path)}: no services")
        return
    for name, service in services.items():
        if not isinstance(service, dict):
            continue
        build = service.get("build")
        context = build.get("context") if isinstance(build, dict) else build
        if isinstance(context, str) and context.startswith(("./", "../")):
            build_dir = (path.parent / context).resolve()
            if not build_dir.is_dir():
                WARNINGS.append(f"{display(path)}: {name} build context absent: {context}")
        for volume in service.get("volumes", []):
            source = (volume.get("source") if isinstance(volume, dict)
                      and volume.get("type") == "bind" else
                      volume.split(":", 1)[0] if isinstance(volume, str) else None)
            if not isinstance(source, str):
                continue
            if source.startswith(("./monitoring/", "./nginx/")) and path.parent == ROOT:
                ERRORS.append(f"{display(path)}: outdated infrastructure mount: {source}")
            if source.startswith(("./", "../")) and (
                check_all_relative_mounts or source.startswith("./infra/")
            ):
                target = path.parent / source
                if not target.exists():
                    ERRORS.append(f"{display(path)}: missing configuration mount: {source}")


def check_profile(path: Path, expected_namespaces: set[str]) -> None:
    if not path.is_dir():
        ERRORS.append(f"missing profile directory: {display(path)}")
        return
    documents = []
    for file in sorted(path.iterdir()):
        if file.is_file() and (file.suffix in {".yaml", ".yml"}
                               or file.name.endswith(".yaml.example")):
            documents.extend((file, doc) for doc in parse_yaml(file))
    by_key = {}
    by_namespace = set()
    for file, obj in documents:
        if not isinstance(obj, dict):
            ERRORS.append(f"{display(file)}: manifest must be a mapping")
            continue
        metadata = obj.get("metadata") or {}
        kind, name = obj.get("kind"), metadata.get("name")
        ns = metadata.get("namespace", "")
        if not obj.get("apiVersion") or not kind or not name:
            ERRORS.append(f"{display(file)}: missing Kubernetes identity fields")
            continue
        if kind == "Namespace":
            by_namespace.add(name)
        key = (kind, ns, name)
        if key in by_key:
            ERRORS.append(f"{display(path)}: duplicate resource {kind}/{ns}/{name}")
        by_key[key] = obj
    if by_namespace != expected_namespaces:
        ERRORS.append(f"{display(path)}: namespace definitions do not match profile")
    for (kind, ns, name), obj in by_key.items():
        if ns and ns not in expected_namespaces:
            ERRORS.append(f"{display(path)}: {kind}/{name} targets unexpected namespace {ns}")
        spec = obj.get("spec") or {}
        if kind in {"Deployment", "StatefulSet"}:
            template = spec.get("template") or {}
            labels = (template.get("metadata") or {}).get("labels", {})
            selector = (spec.get("selector") or {}).get("matchLabels", {})
            if not selector or any(labels.get(k) != v for k, v in selector.items()):
                ERRORS.append(f"{display(path)}: {kind}/{name} selector does not match pod labels")
            for volume in (template.get("spec") or {}).get("volumes", []):
                ref = (volume.get("persistentVolumeClaim") or {}).get("claimName")
                if ref and ("PersistentVolumeClaim", ns, ref) not in by_key:
                    WARNINGS.append(f"{display(path)}: {kind}/{name} requires externally provisioned PVC {ref}")
        if kind == "Ingress":
            for rule in spec.get("rules", []):
                for route in (rule.get("http") or {}).get("paths", []):
                    service = ((route.get("backend") or {}).get("service") or {}).get("name")
                    if service and ("Service", ns, service) not in by_key:
                        WARNINGS.append(f"{display(path)}: Ingress/{name} requires external Service {ns}/{service}")
    print(f"{display(path)}: {len(by_key)} Kubernetes resource identities")


def main() -> int:
    for required in ("k8s/namespace.yaml", "k8s/legacy/namespace.yaml",
                     "monitoring/docker-compose.monitoring.yml",
                     "nginx/nginx.conf", "terraform/main.tf", "terraform/variables.tf"):
        require(INFRA / required)
    check_profile(INFRA / "k8s", {"neuropredict", "neuropredict-monitoring"})
    check_profile(INFRA / "k8s" / "legacy", {"neuropredict-ai"})
    check_compose(ROOT / "docker-compose.yml", False)
    check_compose(ROOT / "docker-compose.prod.yml", False)
    check_compose(INFRA / "monitoring" / "docker-compose.monitoring.yml", True)
    for path in sorted((INFRA / "monitoring").rglob("*")):
        if not path.is_file() or path.name == "docker-compose.monitoring.yml":
            continue
        if path.suffix in {".yml", ".yaml"}:
            parse_yaml(path)
        elif path.suffix == ".json":
            try:
                json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                ERRORS.append(f"{display(path)}: invalid JSON")
    for workflow in ("infra-validate.yml", "cd-prod.yml", "deploy-production.yml"):
        parse_yaml(ROOT / ".github" / "workflows" / workflow)
    for message in sorted(set(WARNINGS)):
        print(f"WARNING: {message}")
    for message in sorted(set(ERRORS)):
        print(f"ERROR: {message}", file=sys.stderr)
    print(f"Offline checks: {len(set(ERRORS))} errors, {len(set(WARNINGS))} warnings.")
    print("No cluster, Docker engine, Nginx server, or Terraform provider was contacted.")
    return 1 if ERRORS else 0


if __name__ == "__main__":
    raise SystemExit(main())
