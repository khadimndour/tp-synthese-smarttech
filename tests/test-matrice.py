#!/usr/bin/env python3
"""Tests des droits Samba, generes a partir de spec/matrice-droits.yaml.
Usage : python3 tests/test-matrice.py spec/matrice-droits.yaml
Variable SRV pour changer de serveur (defaut : srv.glsi.lan)."""
import getpass, os, subprocess, sys, tempfile
import yaml

SRV = os.environ.get("SRV", "srv.glsi.lan")
resultats = []

def verifier(libelle, condition):
    resultats.append(condition)
    print(f"[{'OK' if condition else 'KO'}] {libelle}")

def smbclient(partage, args, commande):
    cmd = ["smbclient", f"//{SRV}/{partage}"] + args + ["-c", commande]
    return cmd

def executer(cmd, mdp=None):
    env = dict(os.environ)
    if mdp is not None:
        env["PASSWD"] = mdp          # evite le mot de passe dans la ligne de commande
    try:
        r = subprocess.run(cmd, env=env, capture_output=True, text=True,
                           timeout=30, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    return r.stdout + r.stderr

def lecture_ok(sortie):
    return "blocks of size" in sortie and "NT_STATUS" not in sortie

def main(chemin):
    with open(chemin) as f:
        m = yaml.safe_load(f)
    commun = os.environ.get("SMB_PASS")
    mdp = {u["nom"]: commun or getpass.getpass(f"Mot de passe Samba de {u['nom']} : ")
           for u in m["utilisateurs"]}

    with tempfile.NamedTemporaryFile("w", suffix=".txt") as tmp:
        tmp.write("test\n"); tmp.flush()
        for u in m["utilisateurs"]:
            nom = u["nom"]
            verifier(f"{nom} s'authentifie (temoin)", lecture_ok(executer(smbclient(nom, ["-U", nom], "ls"), mdp[nom])))
            for partage, p in m["partages"].items():
                if "chemin" not in p:
                    continue
                membre = p["groupe"] in u["groupes"]
                lire = lecture_ok(executer(smbclient(partage, ["-U", nom], "ls"), mdp[nom]))
                if not membre:
                    verifier(f"{nom} refuse sur {partage}", not lire)
                    continue
                verifier(f"{nom} lit {partage}", lire)
                fichier = f"test-{nom}.txt"
                sortie = executer(smbclient(partage, ["-U", nom],
                                  f"put {tmp.name} {fichier}; rm {fichier}"), mdp[nom])
                peut_ecrire = "NT_STATUS" not in sortie
                attendu = p["droits"] == "rw"
                verifier(f"{nom} {'ecrit' if attendu else 'ne peut pas ecrire'} sur {partage}",
                         peut_ecrire == attendu)
            if "homes" in m["partages"]:
                verifier(f"{nom} accede a son home",
                         lecture_ok(executer(smbclient(nom, ["-U", nom], "ls"), mdp[nom])))

    for partage, p in m["partages"].items():
        if "chemin" not in p:
            continue
        for label, args in (("anonyme", ["-N"]), ("guest", ["-U", "guest%"])):
            sortie = executer(smbclient(partage, args, "ls"))
            verifier(f"acces {label} refuse sur {partage}", not lecture_ok(sortie))

    reussis = sum(resultats)
    print(f"\n{reussis}/{len(resultats)} tests reussis")
    sys.exit(0 if reussis == len(resultats) else 1)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "spec/matrice-droits.yaml")
