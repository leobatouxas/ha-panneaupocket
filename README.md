# PanneauPocket pour Home Assistant

Les panneaux de votre commune dans Home Assistant : une carte pour lire les derniers et les anciens, et un événement à chaque nouveauté pour vos notifications.

Projet indépendant, sans lien avec PanneauPocket. Il lit la page publique de la commune toutes les 30 minutes, car le site n'a pas d'API documentée. Si le site change, la relève peut s'arrêter ; les panneaux déjà enregistrés restent lisibles.

## Installation

1. Dans Paramètres > Marketplace, ajoutez ce dépôt par son lien, installez-le, puis redémarrez Home Assistant.
2. Dans Paramètres > Appareils et services, ajoutez « PanneauPocket » et collez l'adresse de la commune, par exemple `https://app.panneaupocket.com/ville/<identifiant>-<commune>-<code-postal>`.

Pour plusieurs communes, recommencez l'étape 2.

## Carte

```yaml
type: custom:panneaupocket-card
# city_id: "<identifiant>"   # facultatif : une seule commune
```

L'intégration charge la carte elle-même, sans ressource à déclarer. Une adresse qui finit par `?panneau=<id>` ouvre directement ce panneau.

## Entités

- `event.<commune>_panneau` : `new` pour un nouveau panneau, `updated` quand la mairie en modifie un. Attributs : `title`, `summary`, `image`, `url`, `sign_id`, `date`, `kind`.
- `sensor.<commune>_dernier_panneau` : titre du dernier panneau affiché.

## Archive

Un panneau retiré par la mairie reste lisible. Textes : `.storage/panneaupocket.<id>`. Affiches et PDF : dossier `panneaupocket/` de la configuration, servi sans authentification, comme `/local/`.
