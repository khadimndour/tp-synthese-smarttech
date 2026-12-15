\# Montage permanent de pc-win sur cli-linux



Ligne ajoutee dans /etc/fstab de cli-linux :



//pc-win.glsi.lan/Direction /mnt/direction cifs credentials=/root/.cred-pcwin,vers=3.0,seal,\_netdev,nofail 0 0



Le fichier d'identifiants /root/.cred-pcwin appartient a root, droits 600

(-rw-------). Il n'est pas dans le depot.

