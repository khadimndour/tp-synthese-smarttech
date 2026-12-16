###### \# TP de synthèse SMARTTECH (glsi.lan)

###### 

###### Infrastructure de la PME SMARTTECH : DHCP (Kea), DNS, SSH, RDP, noVNC et partage de fichiers SMB/Samba, avec scripts d'automatisation et tests automatisés.

###### 

###### \*\*Binôme :\*\* Khadim Ndour et Papa Alioune Seck

###### 

###### \## Architecture

###### 

###### !\[Schéma réseau](docs/schema.png)

###### 

###### | Machine | Rôle | Adresse (hôte uniquement) | Autre carte |

###### |---|---|---|---|

###### | PC-WIN | Windows 11, partage Direction | 192.168.56.1 | Wi-Fi de la box |

###### | srv | Kea, DNS, SSH, Samba, RDP, noVNC | 192.168.56.10 (ens37) | ens33 en pont (Internet) |

###### | cli-linux | Client Linux | 192.168.56.50 (réservation Kea) | aucune |

###### 

###### \- Domaine : `glsi.lan`

###### \- Alias DNS : `fichiers` et `bureau` pointent vers `srv`

###### \- Kea n'écoute que sur `ens37`, jamais sur la carte en pont.

###### \- Samba est limité à 192.168.56.10.

###### 

###### \## Structure du dépôt

###### 

###### | Dossier | Contenu |

###### |---|---|

###### | `spec/` | `matrice-droits.yaml` : qui accède à quoi, en lecture ou en écriture |

###### | `kea/` | `kea-dhcp4.conf` |

###### | `dns/` | zones directe et inverse, `named.conf.local`, `named.conf.options` |

###### | `samba/` | `smb.conf` |

###### | `ssh/` | `sshd\_config` et `10-glsi.conf` |

###### | `systemd/` | overrides pour que Kea et xrdp démarrent après le réseau |

###### | `services/` | services noVNC et VNC |

###### | `windows/` | `config-partage.ps1` et `reset.ps1` |

###### | `scripts/` | `appliquer-matrice.py` (utilisateurs, groupes, comptes Samba, dossiers) |

###### | `tests/` | `test-tout.py` et `test-matrice.py` |

###### | `docs/` | schéma, captures, preuves, rapport |

###### 

###### \## Utilisation

###### 

###### \### PC-WIN (PowerShell en administrateur)

###### 

###### ```powershell

###### Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

###### .\\windows\\config-partage.ps1    # crée groupe, utilisateur, dossier, partage Direction, règle NRPT

###### .\\windows\\reset.ps1             # remet le PC en état en fin de TP

###### ```

###### 

###### Le mot de passe de `dgwin` est demandé à la saisie. Il n'est jamais écrit dans le dépôt.

###### 

###### \### srv (Linux)

###### 

###### ```bash

###### cd \~/tp-glsi

###### read -rs -p "Mot de passe labo : " SMB\_PASS; export SMB\_PASS; echo

###### sudo --preserve-env=SMB\_PASS python3 scripts/appliquer-matrice.py spec/matrice-droits.yaml

###### ```

###### 

###### Le script lit le YAML et crée ou met à jour les groupes, utilisateurs, comptes Samba et dossiers. Il est relançable sans erreur ni doublon : `\[+]` signale une création, `\[=]` un élément déjà conforme.

###### 

###### \### cli-linux (tests)

###### 

###### ```bash

###### read -rs -p "Mot de passe labo : " SMB\_PASS; export SMB\_PASS; echo

###### python3 tests/test-tout.py spec/matrice-droits.yaml

###### ```

###### 

###### \## Matrice des droits

###### 

###### Source : `spec/matrice-droits.yaml`.

###### 

###### | Utilisateur | Groupes | projets | direction | homes |

###### |---|---|---|---|---|

###### | bouki | glsi | lecture + écriture | refusé | son dossier |

###### | toto | glsi | lecture + écriture | refusé | son dossier |

###### | dg | glsi, direction | lecture + écriture | lecture + écriture | son dossier |

###### 

###### \## Sécurité

###### 

###### \- SMB3 minimum, signature obligatoire.

###### \- Chiffrement exigé sur le partage `direction`.

###### \- Aucun accès invité ni anonyme.

###### \- NetBIOS désactivé (port 139 fermé), Samba limité au réseau hôte uniquement.

###### \- SSH par clé uniquement (mot de passe refusé).

###### \- SMBv1 désactivé sur PC-WIN, partage `Direction` chiffré, droits NTFS restreints au groupe `Direction`, à Système et aux Administrateurs.

###### \- Montage permanent de `//pc-win.glsi.lan/Direction` sur cli-linux avec `seal` et un fichier d'identifiants en `600` (voir `docs/montage-pcwin.md`).

###### \- Aucun mot de passe, aucun fichier `.pcap` ni fichier d'identifiants dans le dépôt.

###### 

###### \## Tests

###### 

###### Une seule commande, depuis cli-linux, exécute 24 vérifications en environ 4 secondes :

###### 

###### 1\. Adresse, serveur DNS et domaine reçus par DHCP

###### 2\. Résolutions DNS : noms directs, inverses et alias `fichiers` et `bureau`

###### 3\. SSH : connexion par clé réussie, connexion par mot de passe refusée

###### 4\. Ports : 22, 53, 445, 3389 et 6080 ouverts, 139 fermé, Samba à l'écoute sur 192.168.56.10 seulement

###### 5\. Matrice des droits : 20 tests générés à partir du YAML

###### 6\. Refus de l'accès anonyme et de l'accès invité sur projets et direction

###### 7\. Chiffrement sur direction : accès chiffré réussi, client SMB2 refusé

###### 

###### Résultat : \*\*24/24 tests réussis\*\*.

###### 

###### Les sorties de preuve sont dans `docs/preuves/`.

