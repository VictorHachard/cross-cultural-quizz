"""Fabrique video/cours.mp4 : slides (HTML -> PNG via Edge headless) + voix (edge-tts) + ffmpeg.

    pip install edge-tts
    python tools/build_video.py <dossier_de_travail>

Sorties dans le depot : video/cours.mp4 et video/chapitres.js (pour video.html).
"""
import asyncio, html, json, subprocess, sys
from pathlib import Path

import edge_tts

VOICE = "fr-BE-CharlineNeural"
RATE = "+6%"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
ROOT = Path(__file__).resolve().parent.parent
WORK = Path(sys.argv[1]).resolve()
WORK.mkdir(parents=True, exist_ok=True)

# Une slide : ch (chapitre), t (titre), puis au choix
#   items = [(emoji, texte), ...]        liste
#   cols  = [(titre, texte, pays), ...]  2 ou 3 colonnes opposees
#   big   = "texte geant"                + sub
# say = ce que dit la voix.
S = [
 dict(ch="Intro", t="Cross-cultural negotiation", big="Tout le cours", sub="12 chapitres · les mots clés à l'écran · puis le quiz",
  say="Salut ! On va revoir ensemble tout le cours de cross-cultural negotiation, chapitre par chapitre. Tu écoutes, tu regardes les mots clés à l'écran, et ensuite tu vas faire le quiz pour vérifier que c'est rentré."),

 dict(ch="1 · Globalisation", t="Pourquoi on se comprend mal", items=[
   ("🌍", "Le lieu de travail = un melting pot"),
   ("🙈", "Stéréotypes : justifier le rejet de l'Autre"),
   ("🤝", "Belgique ↔ Maghreb : un problème culturel"),
   ("🎭", "Vietnam : sauver la face, pas de l'hypocrisie")],
  say="Chapitre un, la globalisation. Aujourd'hui, le lieu de travail est un melting pot de cultures, donc les malentendus sont partout. Nos stéréotypes servent à justifier le rejet de l'autre. Deux exemples du prof. Les échanges entre la Belgique et le Maghreb baissent, parce que, contrairement aux Italiens, les Belges ne comprennent pas la façon de travailler des Arabes : c'est un problème culturel. Et dans l'entreprise franco-vietnamienne, les Vietnamiens ne sont pas hypocrites : pour eux, sauver la face passe avant le fait de dire les problèmes directement."),

 dict(ch="1 · Globalisation", t="Les 3 amplificateurs d'un clash", items=[
   ("1", "S'appuyer seulement sur sa propre culture"),
   ("2", "Ignorer que le clash est culturel"),
   ("3", "Croire que sa culture est supérieure")],
  say="À retenir : les trois facteurs qui amplifient un clash culturel. Un, chacun s'appuie seulement sur sa propre culture. Deux, on ne sait pas que le problème est d'origine culturelle. Trois, on croit que sa culture est supérieure."),

 dict(ch="2 · Communication", t="Les 3 éléments de la communication", items=[
   ("👀", "Une partie du message est non verbale"),
   ("🔁", "Le feedback est nécessaire"),
   ("📍", "Tout dépend du contexte")],
  say="Chapitre deux, la communication. Trois éléments. Une partie du message n'est pas verbale. Le feedback est nécessaire pour vérifier qu'on s'est compris. Et la communication dépend du contexte : le lieu, l'âge, le statut, et ça nous influence sans qu'on s'en rende compte."),

 dict(ch="2 · Communication", t="High context vs low context", cols=[
   ("High context", "Implicite · silences · sous-entendus · relation · accord oral", "Japon · Chine · pays arabes"),
   ("Low context", "Explicite · précis · technique · logique · accord écrit", "USA · Allemagne · Suisse · Scandinavie")],
  say="La grande distinction du cours : high context contre low context. En high context, le message est implicite : on utilise les silences, les sous-entendus, le capital relationnel. C'est le Japon, la Chine, les pays arabes. En low context, le message est explicite : on est précis, technique, logique, et on veut un accord écrit. C'est les États-Unis, l'Allemagne, la Suisse, la Scandinavie. Astuce : high comme hints, des indices. Low comme littéral."),

 dict(ch="2 · Communication", t="Au Japon, on ne dit pas « non »", items=[
   ("🤫", "Le silence = un refus indirect"),
   ("⏳", "Roger Brown : attendre, puis relancer"),
   ("🏨", "Marc à l'hôtel : personne ne dit « ça ne marche pas »"),
   ("🙇", "La politesse = outil d'harmonie sociale")],
  say="Au Japon, on évite le non direct. On répond de façon conditionnelle, on change de sujet, ou on se tait. Roger Brown, à Tokyo, fait face à trente secondes de silence : il fallait attendre, puis revenir avec une autre proposition. Marc, à l'hôtel, n'a pas internet dans sa chambre, mais personne ne veut lui dire que ça ne marche pas. Et la politesse japonaise est un outil d'harmonie sociale."),

 dict(ch="3a · Status", t="Ce que tu fais ou ce que tu es", cols=[
   ("Achievement", "On vaut par sa performance", "USA · Canada · Australie · Scandinavie"),
   ("Ascription", "Titre, position, âge, autorité", "France · Italie · Japon · Arabie saoudite")],
  say="Chapitre trois, les différences culturelles. D'abord le statut, selon Trompenaars. En culture achievement, tu vaux par ce que tu fais, ta performance : États-Unis, Canada, Australie, Scandinavie. En culture ascription, tu vaux par ce que tu es : ton titre, ta position. C'est la France, l'Italie, le Japon, l'Arabie saoudite. Exemple : Fred Wagner à Francfort échoue parce qu'il est trop jeune, et que ses blagues sont déplacées."),

 dict(ch="3b · Time", t="Monochronic vs polychronic", cols=[
   ("Monochronic", "Une chose à la fois · agenda · engagé envers le travail · relations courtes", "Occident · USA"),
   ("Polychronic", "Plusieurs choses à la fois · engagé envers les personnes · relations à vie", "Bolivie · Inde · Amérique latine · Arabes")],
  say="Ensuite, le temps. Les monochronic font une chose à la fois, suivent l'agenda, et sont engagés envers le travail. C'est l'Occident. Les polychronic font plusieurs choses à la fois et sont engagés envers les personnes, avec des relations pour la vie. C'est la Bolivie, l'Inde, l'Amérique latine, le monde arabe. D'où le cas de Ken Quilty en Bolivie : son client répond au téléphone en pleine réunion, ce n'est pas un manque d'intérêt."),

 dict(ch="3b · Time", t="Le temps, pays par pays", items=[
   ("🇨🇳", "Chine : ponctualité vitale, mais pas en avance au repas"),
   ("🇯🇵", "Japon : consensus long, exécution rapide"),
   ("🕌", "Pays arabes : l'émotion décide, sans échéance"),
   ("🇲🇾", "Malaisie : rubber time"),
   ("🇵🇹", "Portugal : le statut inférieur n'a pas le droit d'être en retard")],
  say="Quelques pays à connaître. En Chine, la ponctualité est vitale, mais arriver en avance à un repas est impoli. Au Japon, il faut un consensus total, donc c'est long, mais ensuite l'exécution est très rapide. Dans les pays arabes, ce sont les émotions qui dominent : accord rapide, exécution sans échéance. En Malaisie, c'est le rubber time, le temps élastique. Et au Portugal, celui qui a le statut inférieur ne fait jamais attendre le supérieur : c'est l'erreur de Fred Gardener à Lisbonne."),

 dict(ch="3c · Action", t="Locus of control", cols=[
   ("USA", "Je contrôle mon destin", "interne"),
   ("Monde arabe", "Le résultat dépend d'Allah", "Inshallah ≈ « si possible »")],
  say="Les attitudes envers l'action. Le concept clé, c'est le locus of control. Aux États-Unis, chacun est responsable de son destin. Dans le monde arabe, le résultat dépend de la volonté d'Allah. Stefan Phillips devenait fou à entendre inshallah : il fallait le traduire par si possible, pas comme une excuse."),

 dict(ch="3d · Religion", t="La pensée chinoise", cols=[
   ("Taoïsme", "Lao Tseu · la voie · non-action · harmonie avec la nature", ""),
   ("Confucianisme", "Une éthique · aînés · groupe · guanxi et face", "Corée du Sud = le plus confucéen"),
   ("Bouddhisme", "Impermanence · pas de vérité éternelle · attachement = souffrance", "")],
  say="Les religions d'Asie. Trois piliers de la pensée chinoise. Le taoïsme, de Lao Tseu : la voie, la non-action, l'harmonie avec la nature. Le confucianisme, qui est une éthique et pas une religion : respect des aînés, le groupe avant l'individu, et c'est là que naissent le guanxi et la face. Le pays le plus confucéen, c'est la Corée du Sud. Et le bouddhisme : l'impermanence, il n'y a pas de vérité éternelle, et la souffrance vient de l'attachement."),

 dict(ch="3d · Religion", t="Japon et Inde", cols=[
   ("Shinto", "Seulement au Japon · les kami · pureté · naissances et mariages", "la mort, c'est bouddhiste"),
   ("Hindouisme", "Karma · réincarnation · réalistes, pas fatalistes", "Brahma crée · Vishnou préserve · Shiva détruit")],
  say="Le shinto n'existe qu'au Japon. Le monde est peuplé d'esprits, les kami, et on insiste sur la pureté. Au Japon, le shinto sert aux naissances et aux mariages, et le bouddhisme à la mort. Comme il n'y a pas de vérité unique, les Japonais gardent les négociations plus ouvertes. L'hindouisme, c'est le karma et la réincarnation. Les hindous ne sont pas fatalistes, ils sont réalistes. La trinité : Brahma la création, Vishnou la préservation, Shiva la destruction."),

 dict(ch="3d · Religion", t="Superstitions en Chine", items=[
   ("4️⃣", "Le 4 porte malheur · le 8 porte bonheur"),
   ("⏰", "Horloge ou montre : le pire cadeau"),
   ("🔪", "Objet tranchant = couper la relation"),
   ("🍐", "Poires = séparation · fleurs coupées = funérailles"),
   ("🧣", "Mouchoir = adieu définitif")],
  say="Les superstitions, souvent demandées. En Chine, le quatre porte malheur et le huit porte bonheur. Les cadeaux à éviter : l'horloge ou la montre, c'est le pire tabou. Un objet tranchant, c'est couper la relation. Les poires, la séparation. Les fleurs coupées, les funérailles. Le mouchoir, un adieu définitif."),

 dict(ch="3e · Gender", t="La place des femmes change", items=[
   ("🇯🇵", "Japon 1550 : libres · dès 1603 : idéal confucéen"),
   ("📉", "70 % quittent leur emploi au premier enfant"),
   ("👩‍💼", "Occidentale au Japon : jamais séductrice"),
   ("🕌", "Islam : la dot reste à la femme · statut qui monte avec l'âge"),
   ("☕", "Arabie : Starbucks sans sirène, IKEA sans femmes")],
  say="Le genre. La place des femmes varie selon la culture et dans le temps. Au Japon, vers mille cinq cent cinquante, elles étaient libres, pouvaient acheter des terres, être samouraïs. À partir de mille six cent trois, c'est l'idéal confucéen, la femme dépendante. Aujourd'hui, soixante-dix pour cent des Japonaises quittent leur emploi au premier enfant. Une femme d'affaires occidentale au Japon ne doit jamais paraître séductrice. Dans le monde islamique, la dot est payée par l'homme et reste à la femme, et son statut augmente avec l'âge. En Arabie saoudite, Starbucks a retiré la sirène de son logo."),

 dict(ch="3f · Trust", t="Cognitive vs affective trust", cols=[
   ("Cognitive — la tête", "Compétences · résultats · fiabilité", "USA · Danemark · Allemagne · Australie · Royaume-Uni"),
   ("Affective — le cœur", "Amitié · empathie · proximité", "Chine · Brésil · Arabie saoudite · Nigeria")],
  say="La confiance. Il y en a deux. La cognitive trust, la confiance de la tête : je te fais confiance pour tes compétences et ta fiabilité. États-Unis, Danemark, Allemagne, Australie, Royaume-Uni. Et l'affective trust, la confiance du cœur : l'amitié, l'empathie. Chine, Brésil, Arabie saoudite, Nigeria. Face à des affectifs, organise des repas, et pendant ces moments, ne parle pas boulot."),

 dict(ch="3g · Face", t="Sauver la face · Verluyten", items=[
   ("🎭", "On ne relève pas les erreurs de l'autre"),
   ("👤", "Flouter l'émetteur : passer par un tiers"),
   ("👥", "Flouter le récepteur : parler au groupe"),
   ("💬", "Flouter le message : question indirecte")],
  say="La face. Sauver la face, c'est accepter l'image que l'autre revendique et ne pas relever ses erreurs. En Chine, la perdre, c'est ne plus pouvoir jouer son rôle en société. Le manager belge en Thaïlande a engueulé sa secrétaire devant tout le monde : critique publique, directe et avec émotion, trois erreurs. Les trois solutions de Verluyten : flouter l'émetteur, en passant par un tiers. Flouter le récepteur, en parlant à tout le groupe. Flouter le message, avec une question indirecte, comme : tu habites toujours loin ?"),

 dict(ch="3g · Guanxi", t="Le guanxi : 3 traits", cols=[
   ("1 · Bilatéral", "On échange des faveurs", ""),
   ("2 · Déséquilibré", "Favorise le plus faible · qui donne gagne du prestige", ""),
   ("3 · Réseau nécessaire", "Les faveurs avant les règles", "")],
  say="Le guanxi, c'est le réseau de relations en Chine. Trois traits. Il est bilatéral : on échange des faveurs. Il est déséquilibré : il favorise le plus faible, et celui qui donne le plus gagne du prestige. Celui qui ne rend pas la faveur perd la face. Et c'est un réseau nécessaire : les faveurs comptent plus que les règles. Un dernier mot : renqing, la distance émotionnelle entre les personnes."),

 dict(ch="3h · Silent language", t="55 · 38 · 7", cols=[
   ("Emotional", "On montre ses émotions", "Italie · France · Espagne · Amérique latine"),
   ("Neutral", "On se contrôle, stick to the point", "Royaume-Uni · Suède · Pays-Bas · Finlande · Allemagne")],
  sub="55 % le corps · 38 % la voix · 7 % les mots",
  say="Le silent language, le non verbal. Trois chiffres : cinquante-cinq pour cent de la communication passe par le corps, trente-huit par la voix, et seulement sept par le sens des mots. Trompenaars distingue les cultures emotional, qui montrent leurs émotions : Italie, France, Espagne, Amérique latine. Et les cultures neutral, qui se contrôlent : Royaume-Uni, Suède, Pays-Bas, Finlande, Allemagne."),

 dict(ch="3h · Silent language", t="Les signes à connaître", items=[
   ("🙂", "Sourire = « non » en Chine"),
   ("👁️", "Regard : essentiel pour les Arabes, irrespect au Japon"),
   ("🤲", "High touch : Méditerranéens, Arabes · low touch : Anglais, Allemands"),
   ("⚪", "Blanc = deuil en Chine · violet = funérailles en Bolivie"),
   ("🧢", "Chapeau vert = femme infidèle en Chine")],
  say="Les signes à connaître. Le sourire peut vouloir dire non en Chine. Le regard dans les yeux est essentiel pour les Arabes et les Latino-Américains, mais c'est un manque de respect au Japon. Les cultures high touch : Méditerranéens, Arabes, Brésiliens. Low touch : Anglais, Allemands. Les couleurs : le blanc, c'est le deuil en Chine. Le violet, les funérailles en Bolivie. Et porter un chapeau vert, en Chine, veut dire que ta femme te trompe."),

 dict(ch="3h · Silent language", t="Les erreurs de marques", items=[
   ("👟", "Umbro Zyklon : le gaz des camps nazis"),
   ("🍺", "Nike Black and Tan : paramilitaires en Irlande"),
   ("🦶", "Puma aux couleurs des Émirats : la semelle insulte"),
   ("🍼", "Gerber en Afrique : l'étiquette montre le contenu"),
   ("🚗", "Mercedes « Bensi » : se précipiter vers la mort")],
  say="Les erreurs de marques. Umbro appelle une chaussure Zyklon, le nom du gaz des camps nazis. Nike sort la Black and Tan, le nom de paramilitaires britanniques en Irlande. Puma fait des baskets aux couleurs des Émirats, alors que montrer la semelle est une insulte. Gerber met un bébé sur l'étiquette en Afrique, où l'étiquette montre ce qu'il y a dedans. Et Mercedes s'appelle Bensi en Chine : se précipiter vers la mort."),

 dict(ch="4 · Culture", t="L'iceberg : 3 niveaux", cols=[
   ("Visible", "Comportements · vêtements · nourriture", ""),
   ("Sous la surface", "Valeurs · famille · rôles", ""),
   ("Au fond", "Religion · ethnie · identité nationale", "")],
  say="Chapitre quatre : qu'est-ce que la culture ? L'image, c'est l'iceberg, avec trois niveaux. En surface, le visible : les comportements, les vêtements, la nourriture. Juste en dessous, les valeurs et la morale sociale. Et tout au fond, les hypothèses de base : la religion, l'ethnie, l'identité nationale. La culture est une programmation mentale, souvent inconsciente."),

 dict(ch="4 · Culture", t="Les triples à retenir", items=[
   ("🧩", "Variables : universelles · culturelles · individuelles"),
   ("👞", "Coutumes : impératives · indifférentes · exclusives"),
   ("👶", "Bandura : observation · imitation · modelling"),
   ("🦎", "S'adapter, sans être un caméléon")],
  say="Trois triples à retenir. Les variables : universelles, culturelles, individuelles. Si quelqu'un est agressif, c'est peut-être juste son caractère, donc individuel. Les coutumes : impératives, comme enlever ses chaussures. Indifférentes, comme aspirer sa soupe en Chine. Exclusives, réservées aux natifs. Et Bandura : on apprend par observation, imitation et modelling. Le message du prof : s'adapter, oui, mais sans être un caméléon."),

 dict(ch="5 · Hofstede", t="6 dimensions", items=[
   ("P", "Power distance"),
   ("I", "Individualism"),
   ("M", "Masculinity"),
   ("U", "Uncertainty avoidance"),
   ("L", "Long term orientation"),
   ("I", "Indulgence — la nouvelle")],
  say="Chapitre cinq, Hofstede. Cinq dimensions, plus une nouvelle. Power distance, individualism, masculinity, uncertainty avoidance, long term orientation, et la sixième, indulgence."),

 dict(ch="5 · Hofstede", t="Power distance · Individualism", cols=[
   ("PDI haut", "L'inégalité est acceptée · l'aîné conseille", "Malaisie 104 · France 68 · Belgique 65"),
   ("PDI bas", "Égalitarisme", "Autriche 11 · Danemark 18"),
   ("Collectiviste", "Le groupe · consensus · la famille décide", "Japon · Chine · Afrique")],
  say="Power distance, c'est à quel point l'inégalité de pouvoir est acceptée. Le record, c'est la Malaisie, cent quatre. Le plus bas, l'Autriche, onze. La Belgique est à soixante-cinq. L'individualisme : aux États-Unis, en France, en Allemagne, c'est le je. Au Japon, en Chine, en Afrique, c'est le groupe : on décide par consensus, et pour un achat, c'est toute la famille qui décide. En Chine, l'accomplissement de soi de Maslow est vu comme égoïste."),

 dict(ch="5 · Hofstede", t="Masculinity · Uncertainty", cols=[
   ("Masculin", "Vivre pour travailler · « Be the best »", ""),
   ("Féminin", "Travailler pour vivre · succès = chance", ""),
   ("UAI fort", "Règles · peur de l'échec · « Test winner »", "Belgique 94 · Russie 95 — Chine 30")],
  say="Masculinité : dans une culture masculine, on vit pour travailler, c'est la compétition, et la pub dit be the best. Dans une culture féminine, on travaille pour vivre, on cherche le consensus, et le succès est attribué à la chance. Uncertainty avoidance : quand c'est fort, on a besoin de règles, on a peur de l'échec, et la pub montre des tests et des preuves. La Belgique est à quatre-vingt-quatorze, très fort. La Chine à trente, très faible."),

 dict(ch="5 · Hofstede", t="Long term · Indulgence", cols=[
   ("Long term", "Patience · face · on épargne", "Hong Kong · Taïwan · Japon · Corée du Sud · Brésil"),
   ("Short term", "Action · on dépense", "USA · Afrique de l'Ouest · Canada · Allemagne · Russie"),
   ("Restraint", "La vie est dure, le devoir d'abord", "≠ Indulgence : être libre")],
  say="Long term : on est patient, on protège la face, on épargne. Hong Kong, Taïwan, Japon, Corée du Sud, Brésil. Short term : on valorise l'action, on dépense vite. Attention au piège : le slide du prof met l'Allemagne et la Russie en short term, avec les États-Unis et le Canada. Suis le slide. Enfin, indulgence : c'est bien d'être libre. Son contraire, restraint : la vie est dure, le devoir passe avant."),

 dict(ch="6 · Lewis", t="3 groupes — When Cultures Collide", cols=[
   ("Linear-active", "Tâche · planning · monochronic", "Anglo-saxons · Europe du Nord · germaniques"),
   ("Multi-active", "Émotion · bavard · relations", "Europe du Sud · Amérique du Sud · Afrique · Arabes · Inde"),
   ("Reactive", "Écoute d'abord, réagit ensuite", "Asie, sauf l'Inde (hybride)")],
  say="Chapitre six, le modèle de Lewis, du livre When Cultures Collide. Trois groupes. Les linear-active : orientés tâche, planificateurs. C'est le monde anglo-saxon, l'Europe du Nord, les pays germaniques. Les multi-active : émotifs, bavards, la famille et les relations d'abord. Europe du Sud, Amérique du Sud, Afrique, monde arabe, Inde. Et les reactive : ils écoutent d'abord et réagissent ensuite. C'est toute l'Asie, sauf le sous-continent indien, qui est hybride."),

 dict(ch="6 · Lewis", t="Au travail, on dévie du type national", items=[
   ("📐", "Ingénieurs et comptables → linear"),
   ("💼", "Commerciaux → multi-active"),
   ("⚖️", "Avocats et médecins → reactive")],
  say="Au travail, les individus s'écartent du type national. Les ingénieurs et les comptables sont plutôt linear. Les commerciaux, multi-active. Les avocats et les médecins, reactive. Conclusion du prof : on a besoin des trois types, selon le poste."),

 dict(ch="7 · Négociation", t="Universalism vs particularism", cols=[
   ("Universalism", "« A deal is a deal » · les règles · contrats · tribunaux", "Suisse 97 · USA 93 · Allemagne"),
   ("Particularism", "« Relationships evolve » · les relations · contrat modifiable", "Népal 36 · Corée · Russie · Chine")],
  sub="Salacuse : 10 facteurs (goal, attitudes, style, communication, time, emotion, agreement form, agreement building, team, risk)",
  say="Chapitre sept, la négociation. Salacuse donne dix façons dont la culture affecte une négociation : par exemple le but, contrat ou relation, et l'attitude, win-lose ou win-win. Trompenaars, lui, oppose universalisme et particularisme. L'universaliste dit a deal is a deal : les règles passent avant les relations. Suisse en tête, puis États-Unis. Le particulariste dit relationships evolve : les relations passent avant les règles, et un contrat se modifie. Le Népal est le plus bas, puis la Corée, la Russie, la Chine."),

 dict(ch="7 · Négociation", t="L'accord : écrit ou oral", items=[
   ("📝", "USA, France : contrat détaillé, avocats"),
   ("🤝", "« My word is my bond » : accord oral, guanxi"),
   ("🇨🇳", "Chine : la vraie négo arrive à la fin"),
   ("😤", "Des clauses trop strictes vexent"),
   ("♟️", "Tactiques chinoises : points mineurs, changer d'interlocuteur, feindre la rupture")],
  say="L'accord. Aux États-Unis et en France, c'est un contrat écrit qui prévoit tout, avec des avocats. En high context, c'est my word is my bond : un engagement oral, garanti par la relation. En Chine, la vraie négociation arrive à la fin de la réunion, et des clauses trop strictes vexent, parce qu'elles laissent entendre que l'autre va tricher. Les tactiques du négociateur chinois : se fixer sur des points mineurs, changer souvent d'interlocuteur, remettre en cause ce qui était acquis, et feindre la rupture."),

 dict(ch="7 · Négociation", t="Les concessions", items=[
   ("🇯🇵", "Japon : globales, à la fin"),
   ("🇷🇺", "Russie : signe de faiblesse"),
   ("🇺🇸", "USA : au début, gage de bonne volonté"),
   ("🇧🇪", "Belgique : habitués au compromis")],
  say="Les concessions, un grand classique. Au Japon, elles sont globales et à la fin. En Russie, concéder est un signe de faiblesse. Aux États-Unis, une concession au début est un gage de bonne volonté. Et les Belges sont habitués au compromis. Retiens aussi que les Occidentaux font des concessions pour conclure plus vite, alors que les Orientaux sont patients."),

 dict(ch="7 · Négociation", t="Deux façons de négocier", cols=[
   ("Distributive", "Slicing the pie · win-lose · la relation ne compte pas", ""),
   ("Integrative", "Expanding the pie · win-win · la relation compte", "")],
  sub="Bon vendeur : Royaume-Uni soft selling · Allemagne hard selling · Mexique prix · Venezuela qualité",
  say="Deux façons de négocier. Distributive : on partage le gâteau, slicing the pie, c'est du win-lose, et la relation ne compte pas. Integrative : on agrandit le gâteau, expanding the pie, win-win, et la relation compte. Et le bon vendeur selon le pays : au Royaume-Uni, soft selling. En Allemagne, hard selling. Au Mexique on insiste sur le prix, au Venezuela sur la qualité."),

 dict(ch="8 · Wursten", t="Les 6 groupes (1/2)", cols=[
   ("Contest", "Compétition · risque · l'échec est positif", "USA · Royaume-Uni · Nouvelle-Zélande"),
   ("Diplomats", "Hiérarchie · honneur · compromis", "France · Belgique · Italie · Espagne · Pologne"),
   ("Network", "Consensus · coopération", "Pays-Bas · Danemark · Suède · Norvège · Finlande")],
  say="Dernier chapitre : les six groupes culturels de Wursten, qui combine quatre dimensions de Hofstede. Un, Contest : la compétition, la prise de risque, l'échec est positif. États-Unis, Royaume-Uni, Nouvelle-Zélande. Deux, Diplomats : la hiérarchie, le sens de l'honneur, le compromis. C'est nous : France, Belgique, Italie, Espagne, Pologne. Trois, Network : le consensus et la coopération. Pays-Bas et pays nordiques."),

 dict(ch="8 · Wursten", t="Les 6 groupes (2/2)", cols=[
   ("Well-oiled machine", "Structure · procédures · pas d'obéissance aveugle", "Allemagne · Autriche · Hongrie · Tchéquie"),
   ("Great Family", "Loyauté · se faire présenter", "Brésil · Russie · Turquie · Portugal · Corée du Sud · Maroc"),
   ("Social Pyramid", "Harmonie · guanxi · indirect", "Chine · Singapour · Hong Kong · Thaïlande · Inde · Malaisie")],
  say="Quatre, Well-oiled machine : la structure et les procédures, mais pas d'obéissance aveugle. Allemagne, Autriche, Hongrie, Tchéquie. Cinq, Great Family : la loyauté, il faut se faire présenter et prendre son temps. Brésil, Russie, Turquie, Portugal, Corée du Sud, Maroc. Six, Social Pyramid : l'harmonie, le guanxi, la communication indirecte. Chine, Singapour, Hong Kong, Thaïlande, Inde, Malaisie."),

 dict(ch="8 · Wursten", t="Les pièges", items=[
   ("⚠️", "Corée du Sud et Portugal → Great Family"),
   ("🇨🇭", "Suisse romande → Diplomats · alémanique → Machine"),
   ("🇮🇳", "Inde → Social Pyramid"),
   ("🇧🇪", "Compromis belge ≠ consensus nordique")],
  say="Les pièges. La Corée du Sud et le Portugal sont dans la Great Family. La Suisse est coupée en deux : romande chez les Diplomats, alémanique dans la Well-oiled machine. L'Inde est dans la Social Pyramid. Et ne confonds pas : dans le compromis belge, chacun obtient quelque chose et on peut le remettre en cause. Dans le consensus nordique, on fabrique le gris ensemble, puis chacun le défend sincèrement."),

 dict(ch="Fin", t="À toi de jouer", big="Réponds à tout", sub="Pas de points négatifs · apprends les pays dans les cases · va faire le quiz",
  say="Voilà, tu as fait le tour. Dernier conseil pour l'examen : il n'y a pas de points négatifs, donc ne laisse jamais une question vide. Apprends surtout les pays dans les cases. Et maintenant, va faire le quiz. Bonne chance !"),
]

CSS = """
*{box-sizing:border-box}html,body{margin:0;width:1920px;height:1080px;overflow:hidden}
body{background:#0e1116;color:#e6edf3;font-family:"Segoe UI","Segoe UI Emoji",sans-serif;padding:70px 96px;
     display:flex;flex-direction:column}
.ch{font-size:30px;letter-spacing:.08em;text-transform:uppercase;color:#4f8cff;font-weight:600}
h1{font-size:76px;margin:14px 0 0;line-height:1.1}
.body{flex:1;display:flex;flex-direction:column;justify-content:center;gap:22px}
.it{display:flex;align-items:center;gap:30px;background:#161b22;border:2px solid #2a323d;border-radius:20px;
    padding:22px 32px;font-size:44px;line-height:1.25}
.it .e{flex:0 0 76px;height:76px;border-radius:16px;background:#1c232d;display:grid;place-items:center;
       font-size:44px;color:#4f8cff;font-weight:700}
.cols{display:grid;gap:28px;min-height:600px}
.col{background:#161b22;border:2px solid #2a323d;border-radius:22px;padding:34px 36px;display:flex;flex-direction:column}
.col h2{margin:0 0 26px;font-size:58px;color:#4f8cff;line-height:1.1}
.col p{margin:0;font-size:46px;line-height:1.45;flex:1}
.col .c{margin-top:26px;font-size:38px;color:#9fe0ae;line-height:1.35}
.big{font-size:170px;font-weight:800;line-height:1;text-align:center}
.sub{font-size:36px;color:#96a3b3;text-align:center;line-height:1.4}
.foot{display:flex;align-items:center;gap:24px;font-size:24px;color:#96a3b3}
.bar{flex:1;height:8px;border-radius:9px;background:#1c232d;overflow:hidden}.bar i{display:block;height:100%;background:#4f8cff}
"""


def page(i, s):
    e = html.escape
    if "cols" in s:
        body = '<div class="cols" style="grid-template-columns:repeat(%d,1fr)">' % len(s["cols"]) + "".join(
            '<div class="col"><h2>%s</h2><p>%s</p>%s</div>' % (
                e(h), e(p).replace(" · ", "<br>"), '<div class="c">%s</div>' % e(c) if c else "")
            for h, p, c in s["cols"]) + "</div>"
        if s.get("sub"):
            body += '<div class="sub">%s</div>' % e(s["sub"])
    elif "items" in s:
        body = "".join('<div class="it"><span class="e">%s</span><span>%s</span></div>' % (e(a), e(b))
                       for a, b in s["items"])
    else:
        body = '<div class="big">%s</div><div class="sub">%s</div>' % (e(s["big"]), e(s.get("sub", "")))
    return ('<!doctype html><meta charset="utf-8"><style>%s</style><div class="ch">%s</div><h1>%s</h1>'
            '<div class="body">%s</div><div class="foot"><span>Cross-cultural negotiation</span>'
            '<div class="bar"><i style="width:%.1f%%"></i></div><span>%d / %d</span></div>') % (
        CSS, e(s["ch"]), e(s["t"]), body, 100 * (i + 1) / len(S), i + 1, len(S))


def run(*a):
    subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "0", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(p)]).strip())


async def tts(i, s):
    out = WORK / ("a%02d.mp3" % i)
    if not out.exists():
        await edge_tts.Communicate(s["say"], VOICE, rate=RATE).save(str(out))


async def main():
    only = "--slides" in sys.argv
    for i, s in enumerate(S):
        h = WORK / ("s%02d.html" % i)
        h.write_text(page(i, s), encoding="utf-8")
        run(EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
            "--window-size=1920,1080", "--screenshot=" + str(WORK / ("s%02d.png" % i)), h.as_uri())
    if only:
        return
    sem = asyncio.Semaphore(4)

    async def one(i, s):
        async with sem:
            await tts(i, s)
    await asyncio.gather(*(one(i, s) for i, s in enumerate(S)))

    t, chapters, lst = 0.0, [], []
    for i, s in enumerate(S):
        d = dur(WORK / ("a%02d.mp3" % i)) + 0.6
        seg = WORK / ("v%02d.mp4" % i)
        run("ffmpeg", "-y", "-loop", "1", "-framerate", "10", "-i", str(WORK / ("s%02d.png" % i)),
            "-i", str(WORK / ("a%02d.mp3" % i)), "-af", "apad", "-t", "%.2f" % d,
            "-c:v", "libx264", "-tune", "stillimage", "-crf", "24", "-pix_fmt", "yuv420p", "-r", "10",
            "-c:a", "aac", "-b:a", "96k", "-ar", "44100", "-ac", "1", str(seg))
        if not chapters or chapters[-1]["title"] != s["ch"]:
            chapters.append({"title": s["ch"], "t": round(t, 1)})
        lst.append("file '%s'" % seg.as_posix())
        t += dur(seg)
    (WORK / "list.txt").write_text("\n".join(lst), encoding="utf-8")
    meta = ";FFMETADATA1\ntitle=Cross-cultural negotiation - tout le cours\n"
    for k, c in enumerate(chapters):
        end = chapters[k + 1]["t"] if k + 1 < len(chapters) else t
        meta += "[CHAPTER]\nTIMEBASE=1/1000\nSTART=%d\nEND=%d\ntitle=%s\n" % (c["t"] * 1000, end * 1000, c["title"])
    (WORK / "meta.txt").write_text(meta, encoding="utf-8")
    (ROOT / "video").mkdir(exist_ok=True)
    run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(WORK / "list.txt"), "-i", str(WORK / "meta.txt"),
        "-map_metadata", "1", "-c", "copy", "-movflags", "+faststart", str(ROOT / "video" / "cours.mp4"))
    (ROOT / "video" / "chapitres.js").write_text(
        "const CHAPITRES = " + json.dumps(chapters, ensure_ascii=False) + ";\n", encoding="utf-8")
    print("duree %.0f s, %d slides, %d chapitres" % (t, len(S), len(chapters)))


asyncio.run(main())
