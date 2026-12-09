# FileView

Parcourir ses fichiers par catégorie, taille ou date.

[Télécharger pour Windows](https://github.com/RZU-IT/FileView/releases/tag/v0.1.0-beta.1)

## Utilisation

Choisir un dossier, rechercher un fichier et consulter son aperçu. La rubrique Doublons regroupe des fichiers de même taille ; elle ne prouve pas que leur contenu est identique. Toute mise à la corbeille demande confirmation.

## Compiler

python -m pip install -r requirements.txt pyinstaller

```sh
python build.py
```

## Validation

Bêta testée sur un PC Windows 11. Scan d’un dossier fictif, catégories, recherche, aperçu et confirmations. Mise à la corbeille réelle d’un fichier jetable. Les ouvertures externes ont été simulées.
Les six programmes ont également été ouverts puis fermés sur un bureau Windows isolé, sans basculer le bureau actif. Ce contrôle de démarrage ne remplace pas un test de chaque fonction sur d’autres PC.

Copyright 2026 RZU Informatique. Les dépendances conservent leurs licences respectives.
