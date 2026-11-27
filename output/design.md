# Document de conception

## Vue d'ensemble

Ce document décrit la conception de l'application permettant aux clients de suivre leur colis en temps réel et de demander des remboursements automatiques. L'application doit répondre à différentes exigences pour améliorer les services logistique et e-commerce.

## Architecture (incluez un diagramme mermaid flowchart)

```mermaid
graph LR
A[Client] -- Envoi de commande --> B[Comptoir]
B -- Stockage --> C[Base de données]
C -- Récupération de données --> D[API Gateway]
D -- Routing vers les composants --> E[Front-end], F[Back-end]
E -- Affichage au client --> A
F -- Envoi d'alertes --> G[Système de messagerie]
G -- Envoi de messages --> H[Client]
```

## Composants et interfaces (rôle, entrées, sorties, exigences couvertes REQ-xx)

### Front-end

* Rôle : Affichage des informations au client.
* Entrées : Données provenant de l'API Gateway.
* Sorties : Aucune.
* Exigences couvertes : REQ-01, REQ-02, REQ-03, REQ-06, REQ-07, REQ-08, REQ-11, REQ-12.

### Back-end

* Rôle : Gère les données et les interactions avec les autres composants.
* Entrées : Données provenant de l'API Gateway et des transporteurs.
* Sorties : Données vers l'API Gateway, le système de messagerie et les transporteurs.
* Exigences couvertes : Toutes les exigences.

### API Gateway

* Rôle : Gère les requêtes HTTP entrantes et sortantes.
* Entrées : Requêtes HTTP provenant du front-end et des transporteurs.
* Sorties : Données vers le front-end, le back-end et les transporteurs.
* Exigences couvertes : Toutes les exigences.

### Base de données

* Rôle : Stockage des données de l'application.
* Entrées : Données provenant du back-end.
* Sorties : Données vers le back-end.
* Exigences couvertes : Toutes les exigences.

### Système de messagerie

* Rôle : Envoi des messages aux clients.
* Entrées : Données provenant du back-end.
* Sorties : Messages vers les clients.
* Exigences couvertes : REQ-02, REQ-06, REQ-07.

### Transporteurs

* Rôle : Fournissent les informations sur le statut des colis.
* Entrées : Données provenant de l'API Gateway.
* Sorties : Données vers l'API Gateway.
* Exigences couvertes : REQ-01, REQ-03, REQ-04, REQ-05, REQ-12.

## Modèles de données

Les modèles de données comprennent les informations sur les commandes, les colis, les clients et les transporteurs. Les données sont stockées dans la base de données et gérées par le back-end.

## Flux de données

1. Le client envoie une commande au Comptoir via le front-end.
2. Le Comptoir stocke les informations de la commande dans la base de données.
3. L'API Gateway récupère les informations de la commande de la base de données et les transmet au front-end pour affichage.
4. Les transporteurs envoient des mises à jour sur le statut des colis à l'API Gateway.
5. L'API Gateway récupère les informations sur le statut des colis des transporteurs et les transmet au back-end.
6. Le back-end gère les données pour déterminer si une commande est en retard ou s'il est nécessaire de déclencher un remboursement automatique.
7. Si nécessaire, le back-end envoie des messages aux clients via le système de messagerie.
8. Le client peut consulter les informations sur son colis et demander un remboursement via le front-end.

## Stack technique

* Front-end : React.js, Redux.
* Back-end : Node.js, Express.js, MongoDB.
* API Gateway : NGINX.
* Système de messagerie : SendGrid.
* Transporteurs : DHL, FedEx, UPS.

## Sécurité et conformité RGPD

La sécurité des données est assurée par l'utilisation de HTTPS pour toutes les communications entre le client et l'API Gateway, ainsi que par la mise en place d'une authentification et d'un autorisation robustes. Les données personnelles sont traitées en conformité avec les règles RGPD.

## Gestion des erreurs

Les erreurs sont gérées par le back-end, qui renvoie un message d'erreur à l'API Gateway pour qu'il soit affiché au client. Les erreurs critiques sont notifiées aux développeurs via une application de gestion des incidents.

## Stratégie de test

La stratégie de test comprend les tests unitaires, les tests d'intégration et les tests fonctionnels. Les tests sont automatisés pour garantir la qualité du code et la conformité aux exigences.

## Points de vigilance qualité

- **Contradiction** (REQ-04, REQ-01) : Le taux de contacts WISMO baisse de 30 % (REQ-04) est en contradiction avec la demande d'alerte automatique au client dès qu'un colis est en retard (REQ-01)
- **Contradiction** (REQ-07, REQ-08) : Pour les clients Premium, le message est validé par un conseiller avant envoi (REQ-07) est en contradiction avec l'envoi par e-mail uniquement (REQ-08)
- **Manque** (RGPD) : Il n'y a pas d'exigence spécifique pour la protection des données personnelles
- **Manque** (Sécurité) : Aucune exigence sur les droits d'accès, l'authentification ou la traçabilité.
