"""Política de aceitação dos relatórios Bandit e Trivy. Só usa a biblioteca padrão."""
import json
import sys
from collections import Counter
from pathlib import Path


REPORTS = ("bandit", "sca", "iac", "image")
LEVELS = {"LOW", "MEDIUM", "HIGH", "CRITICAL", "UNKNOWN", "UNDEFINED"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def level(value):
    require(value in LEVELS, f"Nível desconhecido ou ausente: {value!r}")
    return value


def bandit_observations(data):
    require(data["errors"] == [], "Bandit registou ficheiros com erro")
    require(data["metrics"]["_totals"]["loc"] > 0, "Bandit sem linhas de código")
    require(isinstance(data["results"], list), "Lista de resultados Bandit inválida")
    observations = []
    for issue in data["results"]:
        severity = level(issue["issue_severity"])
        confidence = issue["issue_confidence"]
        require(confidence in {"LOW", "MEDIUM", "HIGH", "UNDEFINED"}, "Confiança inválida")
        observations.append((severity, severity == "HIGH" and confidence in {"MEDIUM", "HIGH"}))
    return observations


def trivy_observations(data, scan):
    require(data["SchemaVersion"] == 2, "Versão de relatório Trivy incompatível")
    results = data["Results"]
    require(isinstance(results, list) and results, "Trivy sem alvos analisados")
    if scan == "sca":
        targets = {(r["Target"], r["Type"]) for r in results}
        require({("package-lock.json", "npm"), ("uv.lock", "uv")} <= targets, "Falta um lockfile")
    if scan == "image":
        types = {r["Type"] for r in results}
        require({"debian", "python-pkg"} <= types, "Falta inventário Debian ou Python na imagem")
    if scan == "iac":
        results = [r for r in results if r["Type"] == "dockerfile"
                   and Path(r["Target"]).name == "default.Dockerfile"]
        require(len(results) == 1, "Dockerfile de produção ausente ou ambíguo")
    observations = []
    for result in results:
        if scan == "iac":
            summary = result["MisconfSummary"]
            require(summary.get("Successes", 0) + summary.get("Failures", 0) > 0, "Sem verificações IaC")
            issues = [i for i in result.get("Misconfigurations", []) if i["Status"] == "FAIL"]
            require(len(issues) == summary.get("Failures", 0), "Resumo IaC incoerente")
        else:
            issues = result.get("Vulnerabilities", [])
            require(result.get("Packages") or issues, "Inventário de pacotes vazio")
        require(isinstance(issues, list), "Lista de ocorrências Trivy inválida")
        for issue in issues:
            severity = level(issue["Severity"])
            observations.append((severity, severity in {"HIGH", "CRITICAL"}))
    return observations


def evaluate(scan, data):
    observations = bandit_observations(data) if scan == "bandit" else trivy_observations(data, scan)
    blocked = sum(block for _, block in observations)
    return {
        "decisao": "BLOQUEAR" if blocked else "PASSAR",
        "ocorrencias": len(observations),
        "bloqueantes": blocked,
        "por_gravidade": dict(sorted(Counter(severity for severity, _ in observations).items())),
    }


def run(directory):
    decisions = {}
    status = 0
    for scan in REPORTS:
        try:
            data = json.loads((directory / f"{scan}.json").read_text(encoding="utf-8-sig"))
            decisions[scan] = evaluate(scan, data)
            if decisions[scan]["bloqueantes"]:
                status = max(status, 1)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            decisions[scan] = {"decisao": "ERRO", "motivo": str(error)}
            status = 2
    summary = {"decisao": ["PASSAR", "BLOQUEAR", "ERRO"][status], "controlos": decisions}
    encoded = json.dumps(summary, ensure_ascii=False, indent=2)
    (directory / "gates.json").write_text(encoded + "\n", encoding="utf-8")
    print(encoded)
    return status


if __name__ == "__main__":
    sys.exit(run(Path(sys.argv[1])))
