"""Run HubGripper calibration and save complete results to garra_cores.py."""
import re
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
CONFIG = BASE / "garra_cores.py"
CALIBRATIONS = {
    "A": ("calibrar_preto_branco.py", ("PB_POR_REFLEXAO", "REFL_BRANCO_MIN", "REFL_PRETO_MIN", "AMB_PRETO_MAX")),
    "F": ("calibrar_preto_branco_F.py", ("PB_POR_REFLEXAO_F", "REFL_BRANCO_MIN_F", "REFL_PRETO_MIN_F", "AMB_PRETO_MAX_F")),
}

def main():
    if len(sys.argv) != 2 or sys.argv[1].upper() not in CALIBRATIONS:
        print("Uso: python atualizar_calibracao_pb.py A|F")
        return 2
    sensor = sys.argv[1].upper()
    script, names = CALIBRATIONS[sensor]
    cmd = ["pybricksdev", "run", "ble", "--name", "HubGripper", script]
    print("Executando:", " ".join(cmd), flush=True)
    try:
        proc = subprocess.Popen(cmd, cwd=str(BASE), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, bufsize=1)
    except OSError as error:
        print("Nao foi possivel iniciar pybricksdev:", error)
        return 1
    lines = []
    for line in proc.stdout:
        print(line, end="", flush=True)
        lines.append(line)
    code = proc.wait()
    output = "".join(lines)
    values = {}
    for name in names:
        found = re.findall(r"\b" + re.escape(name) + r"\s*=\s*(True|False|-?\d+)\b", output)
        if found:
            values[name] = found[-1]
    if "RESULTADO:" not in output or len(values) != len(names):
        print("\nSem atualizacao: coleta incompleta ou calibrador interrompido.")
        return code or 1
    text = CONFIG.read_text(encoding="utf-8")
    for name, value in values.items():
        pattern = re.compile(r"(?m)^" + re.escape(name) + r"\s*=.*$")
        text, count = pattern.subn(name + " = " + value, text, count=1)
        if count != 1:
            print("Nao encontrei", name, "em garra_cores.py; nenhuma atualizacao gravada.")
            return 1
    temp = CONFIG.with_name(CONFIG.name + ".tmp")
    temp.write_text(text, encoding="utf-8")
    temp.replace(CONFIG)
    print("\ngarra_cores.py atualizado para o sensor", sensor + ".")
    return code

if __name__ == "__main__":
    sys.exit(main())
