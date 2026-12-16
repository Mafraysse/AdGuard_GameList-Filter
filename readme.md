# School Web Filter

**AdGuard and Mobileconfig (Apple)** — listes de blocage pour établissements scolaires : jeux, messageries, réseaux sociaux.

---

## 🇫🇷 Français

### Description

Listes de blocage pour **contrôler l'accès dans les établissements scolaires** (écoles, collèges, lycées) et les environnements d'entreprise, en particulier pour les établissements **sans MDM** souhaitant filtrer le web via AdGuard Home ou un profil de configuration Apple.

Les listes sont réparties en trois catégories, utilisables séparément :

| Dossier | Contenu | Domaines |
|---------|---------|----------|
| [`jeux/`](jeux/) | Jeux en ligne, jeux flash, jeux navigateur, plateformes de jeux | ~4 800 |
| [`messageries/`](messageries/) | Messageries instantanées (WhatsApp, Telegram, Signal, Viber, WeChat, Slack, Skype…) | ~50 |
| [`reseaux-sociaux/`](reseaux-sociaux/) | Réseaux sociaux (TikTok, Instagram, Facebook, X, Snapchat, Discord, Pinterest, Twitch…) | ~970 |

Chaque dossier contient :

| Fichier | Description |
|---------|-------------|
| `domaines.txt` | Liste des domaines, un par ligne — **seule source à modifier** |
| `<catégorie>-adguard.txt` | Liste au format AdGuard (`\|\|domaine^`) |
| `<catégorie>-apple.mobileconfig` | Profil de configuration Apple pour iOS/iPadOS |

> Les listes AdGuard et les profils Apple sont **générés** depuis `domaines.txt` par `domains.py`. Ne les modifiez pas à la main : utilisez les scripts ci-dessous, ou éditez `domaines.txt` puis lancez `./domains.py build`.

### Utilisation

#### AdGuard / AdGuard Home
Ajouter comme liste de blocage personnalisée l'adresse de la ou des catégories voulues :

| Catégorie | Adresse |
|-----------|---------|
| Jeux | `https://raw.githubusercontent.com/Mafraysse/School-Web-Filter/main/jeux/jeux-adguard.txt` |
| Messageries | `https://raw.githubusercontent.com/Mafraysse/School-Web-Filter/main/messageries/messageries-adguard.txt` |
| Réseaux sociaux | `https://raw.githubusercontent.com/Mafraysse/School-Web-Filter/main/reseaux-sociaux/reseaux-sociaux-adguard.txt` |

> L'ancienne adresse (`AdGuard_games_streaming_social_list.txt` à la racine) reste disponible et à jour : c'est une copie de la liste **jeux**, conservée pour les abonnements existants.

#### Apple (iOS / iPadOS)
Installer le fichier `<catégorie>-apple.mobileconfig` voulu sur l'appareil.
Les profils utilisent le filtre natif Apple (`com.apple.webcontent-filter`) avec `DenyListURLs`.
> Compatible appareils non supervisés (iOS 16+).

### Scripts de maintenance

Catégories : `jeux`, `messageries`, `reseaux-sociaux`.

| Script | Description |
|--------|-------------|
| `domains.py` | Générateur unique : normalise les fichiers `domaines.txt` (minuscules, tri, doublons, validation), puis génère les listes AdGuard et les profils Apple. Sous-commandes `build`, `check`, `add`, `remove` (correspondance exacte : retirer `games.fr` ne touche pas `1001games.fr`). |
| `check_urls.py` | Repère les domaines qui n'existent plus dans le DNS (NXDOMAIN sur deux résolveurs publics, contre-vérifié), sans rien modifier par défaut. Avec `--apply` : suppression après confirmation, puis régénération des listes. |

Les domaines saisis sont normalisés automatiquement : `https://www.Site.com/` devient `www.site.com`, `||site.com^` devient `site.com`, les domaines accentués sont convertis en punycode. Les entrées invalides (espaces, `?`, `#`…) sont refusées.

#### Ajouter des domaines
```bash
./domains.py add jeux                          # collez les domaines (un par ligne), puis Ctrl+D
./domains.py add messageries site1.com site2.fr   # ou directement en arguments
```

#### Supprimer des domaines
```bash
./domains.py remove reseaux-sociaux site1.com   # ou sans domaine pour une saisie interactive
```
Si le domaine n'est pas trouvé, le script affiche les entrées proches (sous-domaines, chemins) sans les supprimer.

#### Régénérer ou vérifier les listes
```bash
./domains.py build            # toutes les catégories, après une modification manuelle de domaines.txt
./domains.py build jeux       # une seule catégorie
./domains.py check            # vérifie que tout est à jour, ne modifie rien (code 1 sinon)
```

#### Vérifier les URLs
```bash
./check_urls.py                         # toutes les catégories, liste les domaines inexistants, ne modifie rien
./check_urls.py --categorie jeux        # une seule catégorie
./check_urls.py --apply                 # supprime après confirmation et régénère les listes
./check_urls.py --resolvers 1.1.1.1 8.8.8.8   # si un résolveur par défaut est injoignable
```

#### Réintégrer des domaines retirés à tort
Le nettoyage du 28/03/2026 (ancien script wget) a retiré environ 6 500 domaines de la liste jeux, dont des sites toujours actifs.
`jeux/restore_candidates.txt` contient tous les domaines retirés au fil de l'historique git.
```bash
./check_urls.py --restore jeux/restore_candidates.txt           # liste ceux qui existent encore
./check_urls.py --restore jeux/restore_candidates.txt --apply   # les réintègre et régénère les listes
```

### Sources

- [Université Toulouse 1 Capitole](http://dsi.ut-capitole.fr/blacklists/) — Fabrice Prigent
- [Shub — games-blocklist](https://gitlab.com/5hub/games-blocklist/-/blob/master/filter.txt)
- brandonlang2 — [Spiceworks Community](https://community.spiceworks.com/topic/1972247-web-filtering-in-a-high-school-my-experience-list-and-ps-script-included)
- [AdGuard HostlistsRegistry](https://github.com/AdguardTeam/HostlistsRegistry) — services bloqués (groupes gaming, messenger, social_network)
- [7R0N1X](https://github.com/7R0N1X) — contributions supplémentaires

---

## 🇬🇧 English

### Description

Blocklists designed to **control access in school environments** (primary, secondary, and high schools) and corporate networks, especially for institutions **without MDM** looking to filter web access via AdGuard Home or an Apple configuration profile.

The lists are split into three categories that can be used independently:

| Folder | Content | Domains |
|--------|---------|---------|
| [`jeux/`](jeux/) | Online games, flash games, browser games, gaming platforms | ~4,800 |
| [`messageries/`](messageries/) | Instant messaging (WhatsApp, Telegram, Signal, Viber, WeChat, Slack, Skype…) | ~50 |
| [`reseaux-sociaux/`](reseaux-sociaux/) | Social networks (TikTok, Instagram, Facebook, X, Snapchat, Discord, Pinterest, Twitch…) | ~970 |

Each folder contains:

| File | Description |
|------|-------------|
| `domaines.txt` | Domain list, one per line — **the only file to edit** |
| `<category>-adguard.txt` | AdGuard-format list (`\|\|domain^`) |
| `<category>-apple.mobileconfig` | Apple configuration profile for iOS/iPadOS |

> AdGuard lists and Apple profiles are **generated** from `domaines.txt` by `domains.py`. Do not edit them by hand: use the scripts below, or edit `domaines.txt` and run `./domains.py build`.

### Usage

#### AdGuard / AdGuard Home
Add the URL of the categories you want as a custom blocklist:

| Category | URL |
|----------|-----|
| Games | `https://raw.githubusercontent.com/Mafraysse/School-Web-Filter/main/jeux/jeux-adguard.txt` |
| Messaging | `https://raw.githubusercontent.com/Mafraysse/School-Web-Filter/main/messageries/messageries-adguard.txt` |
| Social networks | `https://raw.githubusercontent.com/Mafraysse/School-Web-Filter/main/reseaux-sociaux/reseaux-sociaux-adguard.txt` |

> The former URL (`AdGuard_games_streaming_social_list.txt` at the root) is still available and kept up to date: it is a copy of the **games** list, kept for existing subscriptions.

#### Apple (iOS / iPadOS)
Install the desired `<category>-apple.mobileconfig` file on the device.
The profiles use the native Apple web content filter (`com.apple.webcontent-filter`) with `DenyListURLs`.
> Compatible with unsupervised devices (iOS 16+).

### Maintenance Scripts

Categories: `jeux` (games), `messageries` (messaging), `reseaux-sociaux` (social networks).

| Script | Description |
|--------|-------------|
| `domains.py` | Single generator: normalizes the `domaines.txt` files (lowercase, sorted, deduplicated, validated), then builds the AdGuard lists and Apple profiles. Subcommands `build`, `check`, `add`, `remove` (exact match: removing `games.fr` never touches `1001games.fr`). |
| `check_urls.py` | Finds domains that no longer exist in DNS (NXDOMAIN on two public resolvers, double-checked); read-only by default. `--apply` removes them after confirmation and rebuilds the lists. |

#### Add domains
```bash
./domains.py add jeux                             # paste domains (one per line), then Ctrl+D
./domains.py add messageries site1.com site2.fr   # or pass them as arguments
```

#### Remove domains
```bash
./domains.py remove reseaux-sociaux site1.com   # or no domain for interactive input
```

#### Rebuild or check the lists
```bash
./domains.py build            # all categories, after editing domaines.txt by hand
./domains.py build jeux       # a single category
./domains.py check            # checks everything is up to date, changes nothing (exit 1 otherwise)
```

#### Check URLs
```bash
./check_urls.py                     # all categories, lists non-existent domains, changes nothing
./check_urls.py --categorie jeux    # a single category
./check_urls.py --apply             # removes them after confirmation, rebuilds the lists
```

#### Restore wrongly removed domains
```bash
./check_urls.py --restore jeux/restore_candidates.txt           # lists those that still exist
./check_urls.py --restore jeux/restore_candidates.txt --apply   # restores them and rebuilds the lists
```

### Credits

- [Toulouse 1 Capitole University](http://dsi.ut-capitole.fr/blacklists/) — Fabrice Prigent
- [Shub — games-blocklist](https://gitlab.com/5hub/games-blocklist/-/blob/master/filter.txt)
- brandonlang2 — [Spiceworks Community](https://community.spiceworks.com/topic/1972247-web-filtering-in-a-high-school-my-experience-list-and-ps-script-included)
- [AdGuard HostlistsRegistry](https://github.com/AdguardTeam/HostlistsRegistry) — blocked services (gaming, messenger, social_network groups)
- [7R0N1X](https://github.com/7R0N1X) — additional contributions
