#!/usr/bin/env python3
"""Applique spec/matrice-droits.yaml : groupes, utilisateurs, comptes Samba,
dossiers et partages (smb.conf genere). Relancable sans erreur ni doublon.
Mots de passe demandes a l'execution (ou variable SMB_PASS), jamais ecrits."""
import getpass, os, shutil, subprocess, sys, tempfile
import yaml

DEVNULL = subprocess.DEVNULL
SMB_CONF = "/etc/samba/smb.conf"

GLOBAL = """[global]
   workgroup = GLSI
   server string = SMARTTECH srv
   interfaces = 192.168.56.10/24
   bind interfaces only = yes
   smb ports = 445
   disable netbios = yes
   server min protocol = SMB3
   server signing = mandatory
   map to guest = never
   restrict anonymous = 2
   log file = /var/log/samba/log.%m
   max log size = 1000
"""

HOMES = """[homes]
   comment = Dossier personnel
   browseable = no
   read only = no
   guest ok = no
   valid users = %S
   create mask = 0600
   directory mask = 0700
"""

def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)

def existe(cmd):
    return subprocess.run(cmd, stdout=DEVNULL, stderr=DEVNULL).returncode == 0

def comptes_samba():
    out = subprocess.run(["pdbedit", "-L"], capture_output=True, text=True).stdout
    return {l.split(":")[0] for l in out.splitlines() if l}

def generer_smb_conf(m):
    blocs = [GLOBAL]
    for nom, p in m["partages"].items():
        if nom == "homes":
            blocs.append(HOMES)
            continue
        lignes = [f"[{nom}]",
                  f"   path = {p['chemin']}",
                  f"   valid users = @{p['groupe']}",
                  f"   read only = {'no' if p['droits'] == 'rw' else 'yes'}",
                  "   guest ok = no",
                  "   create mask = 0660",
                  "   directory mask = 2770"]
        if p.get("chiffrement") == "required":
            lignes.append("   server smb encrypt = required")
        blocs.append("\n".join(lignes) + "\n")
    return "\n".join(blocs)

def appliquer_smb_conf(m):
    nouveau = generer_smb_conf(m)
    actuel = open(SMB_CONF).read() if os.path.exists(SMB_CONF) else ""
    if nouveau == actuel:
        print("[=] smb.conf")
        return
    with tempfile.NamedTemporaryFile("w", suffix=".conf", delete=False) as t:
        t.write(nouveau)
        tmp = t.name
    if subprocess.run(["testparm", "-s", tmp], stdout=DEVNULL, stderr=DEVNULL).returncode != 0:
        os.unlink(tmp)
        sys.exit("smb.conf genere invalide : rien n'a ete modifie.")
    shutil.copy(tmp, SMB_CONF)
    os.chmod(SMB_CONF, 0o644)
    os.unlink(tmp)
    run(["systemctl", "restart", "smbd"])
    print("[+] smb.conf mis a jour, smbd redemarre")

def main(chemin_yaml):
    if os.geteuid() != 0:
        sys.exit("Lancer avec sudo.")
    with open(chemin_yaml) as f:
        m = yaml.safe_load(f)

    for g in m["groupes"]:
        if not existe(["getent", "group", g]):
            run(["groupadd", g]); print(f"[+] groupe {g}")
        else:
            print(f"[=] groupe {g}")

    deja = comptes_samba()
    for u in m["utilisateurs"]:
        nom, groupes = u["nom"], u["groupes"]
        if not existe(["id", nom]):
            run(["useradd", "-m", "-s", "/usr/sbin/nologin", nom]); print(f"[+] utilisateur {nom}")
        else:
            print(f"[=] utilisateur {nom}")
        run(["usermod", "-G", ",".join(groupes), nom])
        run(["chmod", "700", f"/home/{nom}"])
        if nom not in deja:
            mdp = os.environ.get("SMB_PASS") or getpass.getpass(f"Mot de passe Samba pour {nom} : ")
            run(["smbpasswd", "-a", "-s", nom], input=f"{mdp}\n{mdp}\n", text=True, stdout=DEVNULL)
            print(f"[+] compte Samba {nom}")
        else:
            print(f"[=] compte Samba {nom}")
        run(["smbpasswd", "-e", nom], stdout=DEVNULL)

    for nom, p in m["partages"].items():
        if "chemin" not in p:
            continue
        os.makedirs(p["chemin"], exist_ok=True)
        run(["chgrp", p["groupe"], p["chemin"]])
        run(["chmod", "2770", p["chemin"]])
        print(f"[=] dossier {p['chemin']} -> groupe {p['groupe']}, 2770")

    appliquer_smb_conf(m)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "spec/matrice-droits.yaml")
