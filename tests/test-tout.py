#!/usr/bin/env python3
"""Test unique, a lancer depuis cli-linux.
Usage : python3 tests/test-tout.py spec/matrice-droits.yaml
Verifie : DHCP, DNS, SSH par cle, ports, matrice des droits, invite, chiffrement.
Mot de passe Samba : variable SMB_PASS, sinon demande une fois (jamais ecrit)."""
import getpass, os, socket, subprocess, sys
import yaml

SRV = os.environ.get("SRV", "srv.glsi.lan")
IP_SRV, IP_PC, IP_CLI = "192.168.56.10", "192.168.56.1", "192.168.56.50"
ICI = os.path.dirname(os.path.abspath(__file__))
resultats = []

def verifier(libelle, condition):
    resultats.append(bool(condition))
    print(f"[{'OK' if condition else 'KO'}] {libelle}")

def titre(t):
    print(f"\n== {t} ==")

def sh(cmd, env=None, delai=40):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=delai,
                           stdin=subprocess.DEVNULL, env=env)
    except subprocess.TimeoutExpired:
        return 255, "TIMEOUT"
    return r.returncode, r.stdout + r.stderr

def dig(args):
    return sh(["dig", "+short", "+time=3", "+tries=1"] + args)[1].split()

def port_ouvert(ip, port):
    try:
        with socket.create_connection((ip, port), timeout=3):
            return True
    except OSError:
        return False

def lecture_ok(sortie):
    return "blocks of size" in sortie and "NT_STATUS" not in sortie

def main(chemin):
    with open(chemin) as f:
        m = yaml.safe_load(f)
    if not os.environ.get("SMB_PASS"):
        os.environ["SMB_PASS"] = getpass.getpass("Mot de passe Samba de labo : ")

    titre("DHCP")
    _, out = sh(["ip", "-4", "-o", "addr", "show"])
    verifier(f"adresse {IP_CLI} recue par DHCP", f"{IP_CLI}/24" in out)
    _, out = sh(["resolvectl", "status"])
    verifier(f"serveur DNS {IP_SRV} recu par DHCP",
             any(IP_SRV in l for l in out.splitlines() if "DNS Servers" in l))
    verifier("domaine glsi.lan recu par DHCP", "glsi.lan" in out)

    titre("DNS")
    for h, ip in (("srv", IP_SRV), ("pc-win", IP_PC), ("cli-linux", IP_CLI)):
        verifier(f"{h}.glsi.lan -> {ip}", ip in dig([f"{h}.glsi.lan"]))
    for alias in ("fichiers", "bureau"):
        r = dig([f"{alias}.glsi.lan"])
        verifier(f"alias {alias}.glsi.lan -> srv", "srv.glsi.lan." in r and IP_SRV in r)
    for ip, h in ((IP_SRV, "srv"), (IP_PC, "pc-win"), (IP_CLI, "cli-linux")):
        verifier(f"inverse {ip} -> {h}.glsi.lan", f"{h}.glsi.lan." in dig(["-x", ip]))

    titre("SSH")
    base = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5"]
    rc, out = sh(base + [SRV, "echo SSH_OK"])
    verifier("connexion SSH par cle", rc == 0 and "SSH_OK" in out)
    rc, out = sh(base + ["-o", "PubkeyAuthentication=no",
                         "-o", "PreferredAuthentications=password", SRV, "true"])
    verifier("connexion SSH par mot de passe refusee", rc != 0 and "Permission denied" in out)

    titre("Ports")
    for p, nom in ((22, "SSH"), (53, "DNS"), (445, "SMB"), (3389, "RDP"), (6080, "noVNC")):
        verifier(f"port {p} ({nom}) ouvert sur {IP_SRV}", port_ouvert(IP_SRV, p))
    verifier("port 139 (NetBIOS) ferme", not port_ouvert(IP_SRV, 139))
    rc, out = sh(base + [SRV, "ss -tln"])
    l445 = [l for l in out.splitlines() if ":445 " in l]
    verifier(f"Samba n'ecoute que sur {IP_SRV}:445",
             rc == 0 and bool(l445) and all(f"{IP_SRV}:445" in l for l in l445))

    titre("Matrice des droits et acces invite")
    rc, out = sh([sys.executable, os.path.join(ICI, "test-matrice.py"), chemin], env=os.environ.copy(), delai=240)
    for l in out.strip().splitlines():
        print("   " + l)
    verifier("matrice des droits + refus anonyme/guest (test-matrice.py)", rc == 0)

    titre("Chiffrement")
    chiffre = next((n for n, p in m["partages"].items() if p.get("chiffrement") == "required"), None)
    clair = next((n for n, p in m["partages"].items() if "chemin" in p and not p.get("chiffrement")), None)
    if chiffre:
        groupe = m["partages"][chiffre]["groupe"]
        user = next(u["nom"] for u in m["utilisateurs"] if groupe in u["groupes"])
        env = dict(os.environ, PASSWD=os.environ["SMB_PASS"])
        def acces(partage, option):
            cmd = ["smbclient", f"//{SRV}/{partage}", "-U", user, f"--option={option}", "-c", "ls"]
            return lecture_ok(sh(cmd, env=env)[1])
        verifier(f"{user} accede a {chiffre} avec chiffrement", acces(chiffre, "client smb encrypt=required"))
        if clair:
            verifier(f"{user} accede a {clair} sans chiffrement (temoin)", acces(clair, "client smb encrypt=off"))
        verifier(f"{chiffre} refuse un client SMB2 (sans chiffrement possible)", not acces(chiffre, "client max protocol=SMB2_10"))

    reussis = sum(resultats)
    print(f"\n{reussis}/{len(resultats)} tests reussis")
    sys.exit(0 if reussis == len(resultats) else 1)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "spec/matrice-droits.yaml")
