# Document d'exigences

## Introduction

Spécification consolidée à partir des expressions de besoin d'Orvanne (9 documents sources).

**Arbitrages métier intégrés :** - REQ-01 / REQ-04 : Les alertes automatiques de retard doivent contribuer à réduire de 30 % les contacts WISMO.
- REQ-07 / REQ-08 : Pour les clients Premium, le message est validé par un conseiller avant son envoi par e-mail.

## Exigences

### Exigence 1 : Tableau de bord des retards mis à jour en temps réel pour les équipes transport et les responsables d'entrepôt (REQ-01)

**Priorité :** Haute · **Sources :** B01

**User Story :** En tant que responsable de logistique, je veux avoir un tableau de bord des colis en retard mis à jour en temps réel pour les équipes transport et les responsables d'entrepôt afin de pouvoir agir rapidement sur les retards.

**Règle métier :** Logistique

#### Critères d'acceptation

1. QUAND Afficher les colis en retard par transporteur, par entrepôt (E1, E2, E3) et par région avec la possibilité de descendre jusqu'au colis. Le tableau de bord doit être mis à jour automatiquement à partir d'extractions de Hangar et des fichiers que les transporteurs envoient chaque matin. ALORS le système DOIT le permettre

### Exigence 2 : Alerte automatique au client dès qu'un colis est en retard (REQ-02)

**Priorité :** Haute · **Sources :** B01

**User Story :** En tant que responsable de logistique, je veux que les clients soient informés automatiquement dès qu'un colis est en retard afin de pouvoir agir rapidement sur les retards.

**Règle métier :** Logistique

#### Critères d'acceptation

1. QUAND Le message doit donner la nouvelle date de livraison. Les alertes doivent être envoyées par SMS, pas par e-mail. Un colis est en retard quand il n'est pas livré 48 h après la date promise. ALORS le système DOIT le permettre

### Exigence 3 : Statut colis visible dans la fiche commande pour les 3 transporteurs (REQ-03)

**Priorité :** Haute · **Sources :** B02

**User Story :** En tant que client, je veux que le statut de mon colis soit visible dans la fiche commande pour les 3 transporteurs afin de pouvoir suivre ma livraison.

**Règle métier :** Logistique et e-commerce

#### Critères d'acceptation

1. QUAND Mise en service avant janvier. ALORS le système DOIT le permettre

### Exigence 4 : Le taux de contacts WISMO baisse de 30 % (REQ-04)

**Priorité :** Haute · **Sources :** B02

**User Story :** En tant que responsable de logistique, je veux que le taux de contacts WISMO baisse de 30 % afin de réduire les contacts avec les clients.

**Règle métier :** Logistique et e-commerce

#### Critères d'acceptation

1. QUAND  ALORS le système DOIT le permettre

### Exigence 5 : Aucun message n'est envoyé pour une commande ayant un dossier ouvert (REQ-05)

**Priorité :** Haute · **Sources :** B02

**User Story :** En tant que responsable de logistique, je veux que aucun message n'est envoyé pour une commande ayant un dossier ouvert afin de ne pas inonder les clients avec des messages inutiles.

**Règle métier :** Logistique et e-commerce

#### Critères d'acceptation

1. QUAND  ALORS le système DOIT le permettre

### Exigence 6 : Message d'information uniquement, sans contenu commercial (REQ-06)

**Priorité :** Moyenne · **Sources :** B02

**User Story :** En tant que client, je veux recevoir un message d'information uniquement, sans contenu commercial.

**Règle métier :** Logistique et e-commerce

#### Critères d'acceptation

1. QUAND  ALORS le système DOIT le permettre

### Exigence 7 : Pour les clients Premium, le message est validé par un conseiller avant envoi (REQ-07)

**Priorité :** Moyenne · **Sources :** B02

**User Story :** En tant que client Premium, je veux que mon message soit validé par un conseiller avant envoi afin de ne pas recevoir des messages inutiles.

**Règle métier :** Logistique et e-commerce

#### Critères d'acceptation

1. QUAND  ALORS le système DOIT le permettre

### Exigence 8 : Envoi par e-mail uniquement (REQ-08)

**Priorité :** Basse · **Sources :** B02

**User Story :** En tant que client, je veux recevoir un message par e-mail uniquement.

**Règle métier :** Logistique et e-commerce

#### Critères d'acceptation

1. QUAND  ALORS le système DOIT le permettre

### Exigence 9 : Une commande est en retard dès que la date promise affichée sur Vitrine est dépassée, donc à J+1 matin (REQ-09)

**Priorité :** Basse · **Sources :** B02

**User Story :** En tant que client, je veux être informé dès que ma commande est en retard.

**Règle métier :** Logistique et e-commerce

#### Critères d'acceptation

1. QUAND  ALORS le système DOIT le permettre

### Exigence 10 : Le temps d'affichage acceptable pour le suivi colis dans la fiche commande de Comptoir est moins de 2 secondes (REQ-10)

**Priorité :** Basse · **Sources :** B02

**User Story :** En tant que client, je veux que le temps d'affichage du suivi colis dans la fiche commande de Comptoir soit moins de 2 secondes.

**Règle métier :** Logistique et e-commerce

#### Critères d'acceptation

1. QUAND  ALORS le système DOIT le permettre

### Exigence 11 : Le client retrouve sa commande et voit, pour chaque article, s'il est éligible au retour. (Indispensable) (REQ-11)

**Priorité :** Haute · **Sources :** B03

**User Story :** En tant que client, je veux savoir si chaque article de ma commande est éligible au retour.

**Règle métier :** E-commerce

#### Critères d'acceptation

1. QUAND  ALORS le système DOIT le permettre

### Exigence 12 : Le remboursement est déclenché automatiquement dès le premier scan du colis par le transporteur. (Indispensable) (REQ-12)

**Priorité :** Haute · **Sources :** B03

**User Story :** En tant que client, je veux que mon remboursement soit déclenché automatiquement dès le premier scan du colis par le transporteur.

**Règle métier :** E-commerce

#### Critères d'acceptation

1. QUAND  ALORS le système DOIT le permettre

### Exigence 13 : Arbitrages métier validés (REQ-ARB)

**Priorité :** Haute · **Sources :** Arbitrage humain

**User Story :** En tant que comité de pilotage, je veux que mes arbitrages s'appliquent, afin de lever les ambiguïtés.

**Règle métier :** - REQ-01 / REQ-04 : Les alertes automatiques de retard doivent contribuer à réduire de 30 % les contacts WISMO.
- REQ-07 / REQ-08 : Pour les clients Premium, le message est validé par un conseiller avant son envoi par e-mail.

#### Critères d'acceptation

1. QUAND une règle est concernée par l'arbitrage ALORS le système DOIT appliquer : - REQ-01 / REQ-04 : Les alertes automatiques de retard doivent contribuer à réduire de 30 % les contacts WISMO.
- REQ-07 / REQ-08 : Pour les clients Premium, le message est validé par un conseiller avant son envoi par e-mail.
