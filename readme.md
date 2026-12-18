# School Web Filter

**AdGuard and Mobileconfig (Apple)** — listes de blocage pour établissements scolaires : jeux, messageries, réseaux sociaux.
Blocklists for schools: games, instant messaging, social networks.

[🇫🇷 Français](#-français) · [🇬🇧 English](#-english)

---

## 🇫🇷 Français

### Description

Listes de blocage pour **contrôler l'accès au web dans les établissements scolaires** (écoles, collèges, lycées) et les entreprises, en particulier pour ceux qui n'ont **pas de MDM** et filtrent via AdGuard Home ou un profil de configuration Apple.

Trois catégories, utilisables séparément ou ensemble :

| Catégorie | Contenu | Domaines |
|-----------|---------|----------|
| [`jeux/`](jeux/) | Jeux en ligne, jeux navigateur, plateformes de jeux (Steam, EA, Blizzard, Roblox…) | ~7 100 |
| [`messageries/`](messageries/) | Messageries instantanées (WhatsApp, Telegram, Signal, Viber, WeChat, Slack, Skype…) | ~50 |
| [`reseaux-sociaux/`](reseaux-sociaux/) | Réseaux sociaux (TikTok, Instagram, Facebook, X, Snapchat, Discord, Pinterest, Twitch…) | ~960 |

### Installation

#### AdGuard Home / AdGuard

Dans AdGuard Home : **Filtres → Listes de blocage DNS → Ajouter une liste de blocage → Ajouter une liste personnalisée**, puis collez l'adresse de chaque catégorie voulue. Les listes se mettent à jour automatiquement.

| Catégorie | Adresse d'abonnement |
|-----------|----------------------|
| Jeux | `https://raw.githubusercontent.com/Mafraysse/School-Web-Filter/main/jeux/jeux-adguard.txt` |
| Messageries | `https://raw.githubusercontent.com/Mafraysse/School-Web-Filter/main/messageries/messageries-adguard.txt` |
| Réseaux sociaux | `https://raw.githubusercontent.com/Mafraysse/School-Web-Filter/main/reseaux-sociaux/reseaux-sociaux-adguard.txt` |

Chaque règle bloque le domaine **et tous ses sous-domaines** (`||exemple.com^`). Quelques entrées de la liste jeux visent une page précise (`nick.com/games`) : elles fonctionnent dans les applications AdGuard, mais AdGuard Home, qui filtre au niveau DNS, les ignore.

> **Ancienne adresse :** `AdGuard_games_streaming_social_list.txt`, à la racine du dépôt, reste disponible et à jour. C'est une copie de la liste **jeux**, conservée pour les abonnements existants. Pour un nouvel abonnement, utilisez l'adresse ci-dessus.

#### Apple (iPhone / iPad)

| Catégorie | Profil |
|-----------|--------|
| Jeux | [`jeux/apple/`](jeux/apple/) : **15 profils** (`jeux-apple-01.mobileconfig` à `jeux-apple-15.mobileconfig`), à installer tous |
| Messageries | [`messageries/messageries-apple.mobileconfig`](messageries/messageries-apple.mobileconfig) |
| Réseaux sociaux | [`reseaux-sociaux/apple/`](reseaux-sociaux/apple/) : **2 profils** (`reseaux-sociaux-apple-01.mobileconfig` et `reseaux-sociaux-apple-02.mobileconfig`), à installer tous les deux |

1. Téléchargez le fichier (bouton « Download raw file » sur GitHub) et transférez-le sur l'appareil : AirDrop, courriel ou app Fichiers.
2. Ouvrez-le, puis allez dans **Réglages → Profil téléchargé → Installer**.

Les profils utilisent le filtre web intégré d'Apple (`com.apple.webcontent-filter`, clé `DenyListURLs`) :

- **iOS / iPadOS 16 ou plus récent** : installables sur des appareils **non supervisés**. Avant iOS 16, ce type de profil exige un appareil supervisé.
- Les profils de toutes les catégories peuvent être installés **ensemble** sur le même appareil.
- Contrairement à AdGuard, un profil ne se met pas à jour tout seul : réinstallez-le pour appliquer une nouvelle version. Il remplace alors l'ancien.

> ⚠️ **Limite Apple :** la [documentation d'Apple](https://github.com/apple/device-management/blob/release/mdm/profiles/com.apple.webcontent-filter.yaml) recommande de ne pas dépasser **500 adresses** dans `DenyListURLs`. Chaque domaine n'y figure qu'une fois, en `https://`.
>
> - **Jeux** (~7 100 adresses, 15 profils) et **réseaux sociaux** (~960 adresses, 2 profils) : la liste est découpée en profils de 500 adresses au plus, par ordre alphabétique. Installez **tous** les profils de la catégorie : chacun ne bloque que sa partie de la liste (sa description indique la plage couverte, par exemple « de barajando.com à cookieclickerunblocked.com »). Le profil `01` remplace l'ancien profil unique de la catégorie s'il est installé. Un ajout ou un retrait de domaine décale le découpage : à chaque mise à jour, réinstallez tous les profils de la catégorie et supprimez ceux dont le numéro n'existe plus.
> - **Messageries** (~50 adresses) : un seul profil, dans la limite.
>
> Testez le blocage sur un appareil avant tout déploiement, en particulier avec plusieurs profils installés. Pour une couverture complète, préférez AdGuard Home.

### Minecraft Education

La liste **jeux** bloque Minecraft grand public, mais trois de ses règles bloquent aussi des adresses dont [Minecraft Education](https://education.minecraft.net) a besoin :

| Règle de la liste jeux | Ce qu'elle bloque pour Minecraft Education |
|------------------------|--------------------------------------------|
| `\|\|minecraft.net^` | `education.minecraft.net` : bibliothèque de mondes et de leçons |
| `\|\|minecraft-services.net^` | multijoueur et bibliothèque |
| `\|\|xboxlive.com^` | bibliothèque et leçon de démonstration (service XForge) |

Si votre établissement utilise Minecraft Education avec AdGuard Home, ajoutez ces exceptions dans **Filtres → Règles de filtrage personnalisées**. Elles rouvrent uniquement les adresses de Minecraft Education listées par Microsoft ; le jeu grand public reste bloqué :

```text
@@||education.minecraft.net^
@@||client.discovery.minecraft-services.net^
@@||authorization.franchise.minecraft-services.net^
@@||signal.franchise.minecraft-services.net^
@@||xforge.xboxlive.com^
@@||xforgeassets001.xboxlive.com^
@@||xforgeassets002.xboxlive.com^
```

Microsoft prévient que ces sous-domaines peuvent changer sans préavis. Si Minecraft Education ne fonctionne toujours pas, remplacez-les par les exceptions larges recommandées par Microsoft. Elles rouvrent davantage de services Xbox et Minecraft :

```text
@@||education.minecraft.net^
@@||minecraft-services.net^
@@||xboxlive.com^
```

Les autres adresses utilisées par Minecraft Education (connexion Microsoft, MakeCode, Immersive Reader…) ne sont bloquées par aucune de nos listes, mais elles doivent rester accessibles dans vos autres filtres. Liste complète : [URLs used by Minecraft Education](https://edusupport.minecraft.net/hc/en-us/articles/360047118992).

Les profils Apple ne sont pas concernés : ils recherchent le texte `https://minecraft.net` dans l'adresse visitée, et ce texte n'apparaît pas dans `https://education.minecraft.net`.

### Organisation du dépôt

```text
jeux/                 messageries/          reseaux-sociaux/
├── domaines.txt      ├── domaines.txt      ├── domaines.txt          ← source, seul fichier à modifier
├── jeux-adguard.txt  ├── messageries-…     ├── reseaux-sociaux-…     ← générés
└── apple/            └── messageries-…     └── apple/
    └── jeux-apple-…                            └── reseaux-sociaux-… ← générés, 500 adresses max chacun
domains.py            ← générateur et gestion des domaines
check_urls.py         ← détection des domaines qui n'existent plus
```

Les listes AdGuard et les profils Apple sont **générés** depuis `domaines.txt`. Ne les modifiez pas à la main : utilisez `domains.py`.

### Maintenance

Prérequis : Python 3, sans aucune dépendance (macOS ou Linux). Catégories : `jeux`, `messageries`, `reseaux-sociaux`.

#### Ajouter ou supprimer des domaines
```bash
./domains.py add jeux                             # collez les domaines (un par ligne), puis Ctrl+D
./domains.py add messageries site1.com site2.fr   # ou directement en arguments
./domains.py remove reseaux-sociaux site1.com     # ou sans domaine pour une saisie interactive
```
- Les saisies sont normalisées : `https://www.Site.com/` devient `www.site.com`, `||site.com^` devient `site.com`, les domaines accentués passent en punycode. Les entrées invalides (espaces, `?`, `#`…) sont refusées.
- La comparaison est exacte : retirer `games.fr` ne touche pas `1001games.fr`. Si un domaine est introuvable, le script affiche les entrées proches sans les supprimer.
- Les fichiers générés de la catégorie sont mis à jour automatiquement.

#### Régénérer ou vérifier les listes
```bash
./domains.py build            # toutes les catégories (après une modification manuelle de domaines.txt)
./domains.py build jeux       # une seule catégorie
./domains.py check            # vérifie que tout est à jour, sans rien modifier (code 1 sinon)
```

#### Retirer les domaines qui n'existent plus
`check_urls.py` interroge directement deux résolveurs DNS publics. Il ne considère un domaine comme mort que s'il est inexistant (NXDOMAIN) sur les deux résolveurs, et ce lors de deux passages. Par défaut, il ne modifie rien.
```bash
./check_urls.py                               # toutes les catégories : affiche les domaines inexistants
./check_urls.py --categorie jeux              # une seule catégorie
./check_urls.py --apply                       # supprime après confirmation et régénère les listes
./check_urls.py --resolvers 1.1.1.1 8.8.8.8   # si un résolveur par défaut est injoignable
```
Par sécurité, si plus de 15 % des domaines paraissent inexistants, la suppression est bloquée : le DNS est probablement filtré.

#### Réintégrer des domaines retirés à tort
En mars 2026, l'ancien script de vérification, basé sur wget, a retiré environ 6 500 domaines de la liste jeux, dont des sites toujours actifs. `jeux/restore_candidates.txt` recense les domaines retirés au fil de l'historique git. Une première réintégration a eu lieu le 16/12/2026 : 2 388 domaines ont été remis, après avoir écarté les domaines parkés (à vendre), les pages Google Sites disparues et les domaines hors sujet ou indispensables (YouTube, Windows…). Avant toute nouvelle réintégration, relisez la liste produite.
```bash
./check_urls.py --restore jeux/restore_candidates.txt           # affiche ceux qui existent encore
./check_urls.py --restore jeux/restore_candidates.txt --apply   # les réintègre et régénère les listes
```

### Contribuer

Pour proposer un ajout ou un retrait, ouvrez une issue, ou une pull request qui modifie uniquement le fichier `domaines.txt` de la catégorie concernée, puis lancez `./domains.py build` et `./domains.py check`.

### Sources

- [Université Toulouse 1 Capitole](http://dsi.ut-capitole.fr/blacklists/) — Fabrice Prigent
- [Shub — games-blocklist](https://gitlab.com/5hub/games-blocklist/-/blob/master/filter.txt)
- brandonlang2 — [Spiceworks Community](https://community.spiceworks.com/topic/1972247-web-filtering-in-a-high-school-my-experience-list-and-ps-script-included)
- [AdGuard HostlistsRegistry](https://github.com/AdguardTeam/HostlistsRegistry) — services bloqués (groupes gaming, messenger, social_network)
- [7R0N1X](https://github.com/7R0N1X) — contributions supplémentaires

---

## 🇬🇧 English

### Description

Blocklists to **control web access in schools** (primary, secondary and high schools) and companies, especially for those **without MDM** that filter with AdGuard Home or an Apple configuration profile.

Three categories, usable separately or together (folder names are in French):

| Category | Content | Domains |
|----------|---------|---------|
| [`jeux/`](jeux/) (games) | Online games, browser games, gaming platforms (Steam, EA, Blizzard, Roblox…) | ~7,100 |
| [`messageries/`](messageries/) (messaging) | Instant messaging (WhatsApp, Telegram, Signal, Viber, WeChat, Slack, Skype…) | ~50 |
| [`reseaux-sociaux/`](reseaux-sociaux/) (social networks) | Social networks (TikTok, Instagram, Facebook, X, Snapchat, Discord, Pinterest, Twitch…) | ~960 |

### Installation

#### AdGuard Home / AdGuard

In AdGuard Home: **Filters → DNS blocklists → Add blocklist → Add a custom list**, then paste the URL of each category you want. Lists update automatically.

| Category | Subscription URL |
|----------|------------------|
| Games | `https://raw.githubusercontent.com/Mafraysse/School-Web-Filter/main/jeux/jeux-adguard.txt` |
| Messaging | `https://raw.githubusercontent.com/Mafraysse/School-Web-Filter/main/messageries/messageries-adguard.txt` |
| Social networks | `https://raw.githubusercontent.com/Mafraysse/School-Web-Filter/main/reseaux-sociaux/reseaux-sociaux-adguard.txt` |

Each rule blocks the domain **and all its subdomains** (`||example.com^`). A few entries in the games list target a specific page (`nick.com/games`): they work in AdGuard apps, but AdGuard Home ignores them because it filters at the DNS level.

> **Former URL:** `AdGuard_games_streaming_social_list.txt`, at the repository root, is still available and kept up to date. It is a copy of the **games** list, kept for existing subscriptions. For new subscriptions, use the URL above.

#### Apple (iPhone / iPad)

| Category | Profile |
|----------|---------|
| Games | [`jeux/apple/`](jeux/apple/): **15 profiles** (`jeux-apple-01.mobileconfig` to `jeux-apple-15.mobileconfig`), install them all |
| Messaging | [`messageries/messageries-apple.mobileconfig`](messageries/messageries-apple.mobileconfig) |
| Social networks | [`reseaux-sociaux/apple/`](reseaux-sociaux/apple/): **2 profiles** (`reseaux-sociaux-apple-01.mobileconfig` and `reseaux-sociaux-apple-02.mobileconfig`), install both |

1. Download the file (GitHub's "Download raw file" button) and send it to the device by AirDrop, email or the Files app.
2. Open it, then go to **Settings → Profile Downloaded → Install**.

The profiles use Apple's built-in web content filter (`com.apple.webcontent-filter`, `DenyListURLs` key):

- **iOS / iPadOS 16 or later**: can be installed on **unsupervised** devices. Before iOS 16, this profile type requires a supervised device.
- The profiles of all categories can be installed **together** on the same device.
- Unlike AdGuard lists, a profile does not update itself: reinstall it to apply a new version. The new version replaces the old one.

> ⚠️ **Apple limit:** [Apple's documentation](https://github.com/apple/device-management/blob/release/mdm/profiles/com.apple.webcontent-filter.yaml) recommends no more than **500 URLs** in `DenyListURLs`. Each domain is listed only once, with `https://`.
>
> - **Games** (~7,100 URLs, 15 profiles) and **social networks** (~960 URLs, 2 profiles): the list is split into profiles of at most 500 URLs each, in alphabetical order. Install **all** profiles of the category: each one blocks only its part of the list (its description gives the range it covers, for example "de barajando.com à cookieclickerunblocked.com"). Profile `01` replaces the category's former single profile if it is installed. Adding or removing a domain shifts the split: on every update, reinstall all profiles of the category and remove any whose number no longer exists.
> - **Messaging** (~50 URLs): a single profile, within the limit.
>
> Test blocking on a device before deploying, especially with several profiles installed. For full coverage, use AdGuard Home instead.

### Minecraft Education

The **games** list blocks consumer Minecraft, but three of its rules also block addresses that [Minecraft Education](https://education.minecraft.net) needs:

| Games list rule | What it blocks for Minecraft Education |
|-----------------|----------------------------------------|
| `\|\|minecraft.net^` | `education.minecraft.net`: world and lesson library |
| `\|\|minecraft-services.net^` | multiplayer and library |
| `\|\|xboxlive.com^` | library and demo lesson (XForge service) |

If your school uses Minecraft Education with AdGuard Home, add these exceptions in **Filters → Custom filtering rules**. They only reopen the Minecraft Education addresses listed by Microsoft; the consumer game stays blocked:

```text
@@||education.minecraft.net^
@@||client.discovery.minecraft-services.net^
@@||authorization.franchise.minecraft-services.net^
@@||signal.franchise.minecraft-services.net^
@@||xforge.xboxlive.com^
@@||xforgeassets001.xboxlive.com^
@@||xforgeassets002.xboxlive.com^
```

Microsoft warns that these subdomains may change without notice. If Minecraft Education still does not work, replace them with the broader exceptions Microsoft recommends. They reopen more Xbox and Minecraft services:

```text
@@||education.minecraft.net^
@@||minecraft-services.net^
@@||xboxlive.com^
```

The other addresses Minecraft Education uses (Microsoft sign-in, MakeCode, Immersive Reader…) are not blocked by any of our lists, but they must stay reachable in your other filters. Full list: [URLs used by Minecraft Education](https://edusupport.minecraft.net/hc/en-us/articles/360047118992).

Apple profiles are not affected: they look for the text `https://minecraft.net` in the visited address, and that text does not appear in `https://education.minecraft.net`.

### Repository layout

```text
jeux/                 messageries/          reseaux-sociaux/
├── domaines.txt      ├── domaines.txt      ├── domaines.txt          ← source, the only file to edit
├── jeux-adguard.txt  ├── messageries-…     ├── reseaux-sociaux-…     ← generated
└── apple/            └── messageries-…     └── apple/
    └── jeux-apple-…                            └── reseaux-sociaux-… ← generated, 500 URLs max each
domains.py            ← generator and domain management
check_urls.py         ← finds domains that no longer exist
```

The AdGuard lists and Apple profiles are **generated** from `domaines.txt`. Do not edit them by hand: use `domains.py`.

### Maintenance

Requirements: Python 3, no dependencies (macOS or Linux). Categories: `jeux`, `messageries`, `reseaux-sociaux`.

#### Add or remove domains
```bash
./domains.py add jeux                             # paste domains (one per line), then Ctrl+D
./domains.py add messageries site1.com site2.fr   # or pass them as arguments
./domains.py remove reseaux-sociaux site1.com     # or no domain for interactive input
```
- Input is normalized: `https://www.Site.com/` becomes `www.site.com`, `||site.com^` becomes `site.com`, accented domains are converted to punycode. Invalid entries (spaces, `?`, `#`…) are rejected.
- Matching is exact: removing `games.fr` never touches `1001games.fr`. If a domain is not found, the script lists close entries without removing them.
- The category's generated files are updated automatically.

#### Rebuild or check the lists
```bash
./domains.py build            # all categories (after editing domaines.txt by hand)
./domains.py build jeux       # a single category
./domains.py check            # checks everything is up to date, changes nothing (exit 1 otherwise)
```

#### Remove domains that no longer exist
`check_urls.py` queries two public DNS resolvers directly. A domain counts as dead only if both resolvers report it as non-existent (NXDOMAIN), on two separate passes. By default it changes nothing.
```bash
./check_urls.py                               # all categories: lists non-existent domains
./check_urls.py --categorie jeux              # a single category
./check_urls.py --apply                       # removes them after confirmation and rebuilds the lists
./check_urls.py --resolvers 1.1.1.1 8.8.8.8   # if a default resolver is unreachable
```
As a safeguard, removal is blocked if more than 15% of domains look non-existent, since DNS is then probably being filtered.

#### Restore wrongly removed domains
In March 2026, the old wget-based check script removed about 6,500 domains from the games list, including sites that were still active. `jeux/restore_candidates.txt` lists the domains removed over the git history. A first restore was done on 2026-12-16: 2,388 domains were put back, after excluding parked (for sale) domains, dead Google Sites pages and off-topic or essential domains (YouTube, Windows…). Review the generated list before any new restore.
```bash
./check_urls.py --restore jeux/restore_candidates.txt           # lists those that still exist
./check_urls.py --restore jeux/restore_candidates.txt --apply   # restores them and rebuilds the lists
```

### Contributing

To suggest adding or removing a domain, open an issue, or a pull request that only changes the relevant category's `domaines.txt`, then run `./domains.py build` and `./domains.py check`.

### Credits

- [Toulouse 1 Capitole University](http://dsi.ut-capitole.fr/blacklists/) — Fabrice Prigent
- [Shub — games-blocklist](https://gitlab.com/5hub/games-blocklist/-/blob/master/filter.txt)
- brandonlang2 — [Spiceworks Community](https://community.spiceworks.com/topic/1972247-web-filtering-in-a-high-school-my-experience-list-and-ps-script-included)
- [AdGuard HostlistsRegistry](https://github.com/AdguardTeam/HostlistsRegistry) — blocked services (gaming, messenger, social_network groups)
- [7R0N1X](https://github.com/7R0N1X) — additional contributions
