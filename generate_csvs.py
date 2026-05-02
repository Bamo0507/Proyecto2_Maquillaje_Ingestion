"""
Beauty Hub — CSV Data Generation Script
CC3089 Base de Datos 2, Proyecto No. 2

Single source: dataIngestion/product_info.csv
"""
import ast, csv, re, random
from datetime import date, timedelta
from pathlib import Path

random.seed(123)
BASE = Path(__file__).parent
OUT  = BASE / "output"
OUT.mkdir(exist_ok=True)

PRODUCT_CSV = BASE / "product_info.csv"

# Seccion 1: datos de referencias
SKIN_TYPES = [
    {
        "name": "Grasa",
        "description": "Piel con exceso de producción de sebo, propensa a brillos y obstrucción de poros.",
        "characteristics": "brillo excesivo|poros dilatados|propensa a acné|textura gruesa",
        "recommendedRoutine": "doble limpieza mañana y noche, sérum niacinamida, hidratante oil-free, protector solar gel",
        "avoidIngredients": "aceite mineral|petrolato|lanolina|alcohol SD|aceite de coco",
    },
    {
        "name": "Seca",
        "description": "Piel con poca producción de sebo, tendencia a tirante, descamación y sequedad.",
        "characteristics": "tirante después de lavar|descamación|aspecto opaco|líneas finas visibles",
        "recommendedRoutine": "limpiador cremoso, ácido hialurónico, crema rica en emolientes, aceite facial nocturno",
        "avoidIngredients": "ácido salicílico alta concentración|alcohol denat|retinol sin hidratación|sulfatos",
    },
    {
        "name": "Mixta",
        "description": "Zona T grasa y mejillas normales o secas.",
        "characteristics": "zona T brillosa|mejillas normales o secas|poros visibles en nariz",
        "recommendedRoutine": "limpiador balanceado, hidratante gel-crema, sérum equilibrante, SPF ligero",
        "avoidIngredients": "productos muy oclusivos en zona T|alcohol en mejillas|tónicos astringentes fuertes",
    },
    {
        "name": "Normal",
        "description": "Piel equilibrada, ni muy grasa ni muy seca, con poros pequeños y buena hidratación.",
        "characteristics": "poros pequeños|piel suave y uniforme|pocas imperfecciones|buena elasticidad",
        "recommendedRoutine": "limpiador suave, hidratante ligero, sérum antioxidante, protector solar diario",
        "avoidIngredients": "productos muy oclusivos|exceso de exfoliantes",
    },
    {
        "name": "Sensible",
        "description": "Piel que reacciona fácilmente a ingredientes o factores externos.",
        "characteristics": "enrojecimiento fácil|sensación de ardor|reacciones a fragancias|reactividad climática",
        "recommendedRoutine": "limpiador sin fragancia, sérum calmante, hidratante con ceramidas, SPF mineral",
        "avoidIngredients": "fragancia sintética|alcohol denat|AHA en alta concentración|retinol sin aclimatación",
    },
]

SKIN_CONCERNS = [
    {
        "name": "Acné",
        "description": "Inflamación de los folículos pilosos por exceso de sebo y bacterias.",
        "triggers": "estrés|cambios hormonales|dieta alta en azúcar|productos comedogénicos",
        "recommendedIngredients": "ácido salicílico|niacinamida|benzoyl peroxide|zinc|centella asiatica",
    },
    {
        "name": "Manchas",
        "description": "Hiperpigmentación por exposición solar, cicatrices post-acné o cambios hormonales.",
        "triggers": "exposición UV sin protección|inflamación post-acné|embarazo|anticonceptivos",
        "recommendedIngredients": "vitamina C|ácido kójico|niacinamida|retinol|ácido tranexámico",
    },
    {
        "name": "Envejecimiento",
        "description": "Líneas de expresión, pérdida de firmeza y disminución de colágeno.",
        "triggers": "exposición UV acumulada|tabaco|estrés oxidativo|falta de hidratación",
        "recommendedIngredients": "retinol|péptidos|vitamina C|ácido hialurónico|coenzima Q10",
    },
    {
        "name": "Deshidratación",
        "description": "Falta de agua en las capas superficiales de la piel.",
        "triggers": "ingesta insuficiente de agua|clima seco|calefacción|limpiadores agresivos",
        "recommendedIngredients": "ácido hialurónico|glicerina|urea|aloe vera|beta-glucano",
    },
    {
        "name": "Poros Dilatados",
        "description": "Poros visiblemente agrandados por exceso de sebo o pérdida de elasticidad.",
        "triggers": "genética|exceso de sebo|falta de exfoliación|comedones",
        "recommendedIngredients": "niacinamida|ácido salicílico|retinol|arcilla caolín|zinc",
    },
    {
        "name": "Rojeces",
        "description": "Enrojecimiento persistente o reactivo del rostro.",
        "triggers": "calor|alcohol|picante|estrés|ingredientes irritantes",
        "recommendedIngredients": "centella asiatica|azelaic acid|niacinamida|aloe vera|azufre",
    },
    {
        "name": "Ojeras",
        "description": "Oscurecimiento del área periocular por pigmentación o pérdida de volumen.",
        "triggers": "falta de sueño|genética|deshidratación|alergias",
        "recommendedIngredients": "vitamina C|retinol|cafeína|péptidos|ácido hialurónico",
    },
]

# La categoría tiene 4 propiedades — name, description, isForMakeup, subcategories
CANONICAL_CATEGORIES = [
    {"name": "Hidratante", "isForMakeup": "false", "description": "Cremas y lociones que hidratan y fortalecen la barrera cutánea.", "subcategories": "crema rica|gel hidratante|loción corporal|bálsamo"},
    {"name": "Sérum", "isForMakeup": "false", "description": "Tratamientos concentrados con activos de alta eficacia para concerns específicos.", "subcategories": "sérum vitamina C|sérum retinol|sérum hialurónico|sérum niacinamida"},
    {"name": "Limpiador", "isForMakeup": "false", "description": "Productos para remover impurezas, maquillaje y exceso de sebo del rostro.", "subcategories": "gel limpiador|espuma limpiadora|aceite limpiador|agua micelar"},
    {"name": "Mascarilla", "isForMakeup": "false", "description": "Tratamientos intensivos de uso ocasional.", "subcategories": "mascarilla arcilla|mascarilla hidratante|mascarilla exfoliante|mascarilla de tela"},
    {"name": "Protector Solar", "isForMakeup": "false", "description": "Filtros UV para proteger la piel de radiación UVA y UVB.", "subcategories": "SPF mineral|SPF químico|SPF color|SPF gel"},
    {"name": "Contorno de Ojos", "isForMakeup": "false", "description": "Formulaciones especializadas para el área periocular.", "subcategories": "crema de ojos|sérum de ojos|parches de ojos"},
    {"name": "Exfoliante", "isForMakeup": "false", "description": "Productos que remueven células muertas física o químicamente.", "subcategories": "exfoliante químico AHA|exfoliante químico BHA|scrub físico|peeling"},
    {"name": "Tónico", "isForMakeup": "false", "description": "Preparadores de piel que equilibran pH y potencian la absorción de activos.", "subcategories": "tónico hidratante|tónico exfoliante|essence|agua termal"},
    {"name": "Base de Maquillaje", "isForMakeup": "true", "description": "Productos que unifican y cubren el tono de piel con pigmentación.", "subcategories": "base líquida|base en polvo|BB cream|CC cream|tinte de piel"},
    {"name": "BB Cream", "isForMakeup": "true", "description": "Crema con pigmento ligero que unifica el tono y ofrece hidratación.", "subcategories": "BB cream SPF|BB cream cobertura media|CC cream"},
    {"name": "Corrector", "isForMakeup": "true", "description": "Cobertura concentrada y productos de color para ojos, pómulos y labios.", "subcategories": "corrector líquido|corrector en barra|paleta de sombras|delineador|iluminador|rubor"},
    {"name": "Labial", "isForMakeup": "true", "description": "Productos de color y/o tratamiento para los labios.", "subcategories": "labial cremoso|labial matte|labial líquido|gloss"},
    {"name": "Bálsamo Labial", "isForMakeup": "false", "description": "Productos hidratantes y protectores para los labios.", "subcategories": "bálsamo sin fragancia|bálsamo con SPF|bálsamo de noche"},
    {"name": "Esmalte de Uñas", "isForMakeup": "true", "description": "Lacas de color para uñas de manos y pies.", "subcategories": "esmalte gel|esmalte clásico|base coat|top coat"},
    {"name": "Champú", "isForMakeup": "false", "description": "Productos de limpieza capilar.", "subcategories": "champú antigrasa|champú hidratante|champú anticaspa"},
    {"name": "Acondicionador", "isForMakeup": "false", "description": "Tratamientos capilares que suavizan y nutren.", "subcategories": "acondicionador clásico|mascarilla capilar|leave-in"},
    {"name": "Gel de Ducha", "isForMakeup": "false", "description": "Limpiadores corporales en gel para uso en ducha.", "subcategories": "gel hidratante|gel exfoliante|gel antibacterial"},
    {"name": "Crema Corporal", "isForMakeup": "false", "description": "Hidratantes para el cuerpo.", "subcategories": "crema de manos|loción corporal|aceite corporal|mantequilla corporal"},
    {"name": "Desodorante", "isForMakeup": "false", "description": "Productos que controlan el olor y la transpiración axilar.", "subcategories": "desodorante roll-on|desodorante spray|desodorante stick"},
    {"name": "Perfume", "isForMakeup": "false", "description": "Fragancias para el cuerpo.", "subcategories": "eau de parfum|eau de toilette|eau de cologne|body mist"},
]

# Categorías donde se emite SUITABLE_FOR (Product -> SkinType).
# Skincare + maquillaje facial (base, BB cream, primer)
SUITABLE_FOR_CATEGORIES = {
    "Hidratante",
    "Sérum", 
    "Limpiador", 
    "Mascarilla", 
    "Protector Solar",
    "Contorno de Ojos", 
    "Exfoliante", 
    "Tónico", 
    "Base de Maquillaje", 
    "BB Cream",
}

# Concerns de piel relevantes por categoría de producto
CONCERN_CATEGORY_AFFINITY = {
    "Acné": ["Limpiador", "Sérum", "Hidratante", "Mascarilla", "Tónico"],
    "Manchas": ["Sérum", "Protector Solar", "Hidratante", "Tónico", "Mascarilla"],
    "Envejecimiento": ["Sérum", "Hidratante", "Contorno de Ojos", "Protector Solar", "Mascarilla"],
    "Deshidratación": ["Hidratante", "Sérum", "Tónico", "Mascarilla", "Contorno de Ojos"],
    "Poros Dilatados": ["Limpiador", "Sérum", "Mascarilla", "Tónico", "Hidratante"],
    "Rojeces": ["Hidratante", "Sérum", "Mascarilla", "Limpiador", "Protector Solar"],
    "Ojeras": ["Contorno de Ojos", "Sérum", "Hidratante"],
}

# Tipos de piel por categoría para productos sin flags derivados.
CATEGORY_SKINTYPE_DEFAULTS = {
    "Hidratante": {"Seca": True, "Normal": True, "Mixta": True},
    "Sérum": {"Grasa": True, "Mixta": True, "Normal": True},
    "Limpiador": {"Grasa": True, "Mixta": True, "Normal": True},
    "Mascarilla": {"Grasa": True, "Mixta": True},
    "Protector Solar": {"Normal": True, "Seca": True, "Sensible": True},
    "Contorno de Ojos": {"Normal": True, "Seca": True, "Sensible": True},
    "Exfoliante": {"Grasa": True, "Mixta": True},
    "Tónico": {"Grasa": True, "Mixta": True, "Normal": True},
    "Base de Maquillaje": {"Normal": True, "Mixta": True},
    "BB Cream": {"Normal": True, "Seca": True, "Mixta": True},
}

# Metadata para marcas como aparecen en product_info.csv.
# (country, founded_year, is_luxury, certifications)
BRAND_METADATA = {
    "SEPHORA COLLECTION": ("France", 1969, False, "cruelty-free"),
    "CLINIQUE": ("USA", 1968, False, "cruelty-free"),
    "Dior": ("France", 1946, True, ""),
    "tarte": ("USA", 2000, False, "cruelty-free"),
    "NEST New York": ("USA", 2008, False, ""),
    "Bumble and bumble": ("USA", 1977, False, "cruelty-free"),
    "Kérastase": ("France", 1964, True, ""),
    "TOM FORD": ("USA", 2005, True, ""),
    "Charlotte Tilbury": ("UK", 2013, True, ""),
    "Anastasia Beverly Hills": ("USA", 1997, False, ""),
    "Oribe": ("USA", 2008, True, ""),
    "Moroccanoil": ("Israel", 2008, False, "cruelty-free"),
    "Jo Malone London": ("UK", 1994, True, ""),
    "Hourglass": ("USA", 2004, False, "cruelty-free|vegan"),
    "Fenty Beauty by Rihanna": ("USA", 2017, False, "cruelty-free"),
    "Lancôme": ("France", 1935, True, ""),
    "Kiehl's Since 1851": ("USA", 1851, False, "cruelty-free"),
    "Benefit Cosmetics": ("USA", 1976, False, ""),
    "MAKE UP FOR EVER": ("France", 1984, False, ""),
    "Drybar": ("USA", 2010, False, ""),
    "NARS": ("USA", 1994, False, ""),
    "Laura Mercier": ("USA", 1996, False, ""),
    "Sulwhasoo": ("South Korea", 1966, True, ""),
    "Urban Decay": ("USA", 1996, False, "cruelty-free"),
    "Tatcha": ("USA", 2009, True, ""),
    "Drunk Elephant": ("USA", 2012, False, "cruelty-free"),
    "Sunday Riley": ("USA", 2009, False, "cruelty-free"),
    "Glow Recipe": ("USA", 2017, False, "cruelty-free|vegan"),
    "bareMinerals": ("USA", 1995, False, "cruelty-free"),
    "MAC Cosmetics": ("USA", 1984, False, "cruelty-free"),
    "Too Faced": ("USA", 1998, False, "cruelty-free"),
    "Smashbox": ("USA", 1996, False, "cruelty-free"),
    "Bobbi Brown": ("USA", 1991, False, ""),
    "Estée Lauder": ("USA", 1946, True, ""),
    "Shiseido": ("Japan", 1872, True, ""),
    "SK-II": ("Japan", 1980, True, ""),
    "La Mer": ("USA", 1965, True, ""),
    "Dr. Jart+": ("South Korea", 2004, False, "cruelty-free"),
    "LANEIGE": ("South Korea", 1994, False, "cruelty-free"),
    "Youth To The People": ("USA", 2015, False, "cruelty-free|vegan"),
    "Murad": ("USA", 1989, False, "cruelty-free"),
    "Peter Thomas Roth": ("USA", 1993, False, ""),
    "Perricone MD": ("USA", 1997, False, ""),
    "Philosophy": ("USA", 1996, False, "cruelty-free"),
    "Origins": ("USA", 1990, False, "cruelty-free"),
    "Clarins": ("France", 1954, True, ""),
    "Sisley Paris": ("France", 1976, True, ""),
    "Givenchy": ("France", 1952, True, ""),
    "Yves Saint Laurent": ("France", 1964, True, ""),
    "Guerlain": ("France", 1828, True, ""),
    "Chanel": ("France", 1910, True, ""),
    "Armani Beauty": ("Italy", 1975, True, ""),
    "Valentino Beauty": ("Italy", 1960, True, ""),
    "Viktor&Rolf": ("Netherlands", 1993, True, ""),
    "Maison Margiela": ("France", 1988, True, ""),
    "Byredo": ("Sweden", 2006, True, ""),
    "Le Labo": ("USA", 2006, True, ""),
    "Diptyque": ("France", 1961, True, ""),
    "Acqua di Parma": ("Italy", 1916, True, ""),
    "Frederic Fekkai": ("France", 1995, False, "cruelty-free"),
    "Living Proof": ("USA", 2005, False, "cruelty-free"),
    "Briogeo": ("USA", 2013, False, "cruelty-free|vegan"),
    "Davines": ("Italy", 1983, False, "cruelty-free"),
    "R+Co": ("USA", 2014, False, "cruelty-free"),
    "OUAI": ("USA", 2016, False, "cruelty-free|vegan"),
    "Herbivore": ("USA", 2011, False, "cruelty-free|vegan"),
    "First Aid Beauty": ("USA", 2009, False, "cruelty-free"),
    "Algenist": ("USA", 2011, False, "cruelty-free|vegan"),
    "Biossance": ("USA", 2016, False, "cruelty-free|vegan"),
    "Farmacy": ("USA", 2014, False, "cruelty-free"),
    "Tata Harper": ("USA", 2010, False, "cruelty-free|vegan"),
    "Paula's Choice": ("USA", 1995, False, "cruelty-free"),
    "OLEHENRIKSEN": ("USA", 2000, False, "cruelty-free"),
    "Kate Somerville": ("USA", 2004, False, ""),
    "Dr. Dennis Gross Skincare": ("USA", 2001, False, ""),
    "Supergoop!": ("USA", 2007, False, "cruelty-free"),
    "COOLA": ("USA", 2009, False, "cruelty-free|vegan"),
    "EltaMD": ("USA", 1988, False, ""),
    "Malin+Goetz": ("USA", 2004, False, "cruelty-free|vegan"),
    "Aesop": ("Australia", 1987, False, "cruelty-free|vegan"),
    "Josie Maran": ("USA", 2007, False, "cruelty-free"),
    "Sol de Janeiro": ("USA", 2015, False, "cruelty-free"),
    "Necessaire": ("USA", 2018, False, "cruelty-free|vegan"),
    "MERIT": ("USA", 2021, False, "cruelty-free|vegan"),
    "Westman Atelier": ("USA", 2018, False, "cruelty-free"),
    "Tower 28 Beauty": ("USA", 2019, False, "cruelty-free|vegan"),
    "Saie": ("USA", 2019, False, "cruelty-free|vegan"),
    "Ilia": ("USA", 2011, False, "cruelty-free|vegan"),
    "RMS Beauty": ("USA", 2009, False, "cruelty-free|vegan"),
    "Kosas": ("USA", 2015, False, "cruelty-free|vegan"),
    "Milk Makeup": ("USA", 2016, False, "cruelty-free|vegan"),
    "Ami Colé": ("USA", 2021, False, "cruelty-free|vegan"),
    "NYX Professional Makeup": ("USA", 1999, False, "cruelty-free|vegan"),
    "e.l.f. Cosmetics": ("USA", 2004, False, "cruelty-free|vegan"),
    "The Ordinary": ("Canada", 2016, False, "cruelty-free"),
    "The Inkey List": ("UK", 2018, False, "cruelty-free"),
    "Versed": ("USA", 2019, False, "cruelty-free|vegan"),
    "Good Molecules": ("USA", 2019, False, "cruelty-free|vegan"),
    "CeraVe": ("USA", 2005, False, ""),
    "Neutrogena": ("USA", 1930, False, ""),
    "Vanicream": ("USA", 1986, False, ""),
    "Beekman 1802": ("USA", 2009, False, "cruelty-free"),
    "Kopari": ("USA", 2015, False, "cruelty-free|vegan"),
    "Grown Alchemist": ("Australia", 2007, False, "cruelty-free|vegan"),
    "W3LL PEOPLE": ("USA", 2008, False, "cruelty-free|vegan"),
    "Giorgio Armani": ("Italy", 1975, True, ""),
    "Prada Beauty": ("Italy", 1913, True, ""),
    "Mugler": ("France", 1974, True, ""),
    "Jean Paul Gaultier": ("France", 1976, True, ""),
}

USERNAMES = [
    "maria_glow", "sofia_beauty", "valeria_skin", "isabella_care", "camila_glow",
    "daniela_face", "andrea_beauty", "fernanda_skin", "lucia_glow", "paula_care",
    "gabriela_skin", "adriana_glow", "natalia_beauty", "carolina_skin", "alejandra_glow",
    "monica_care", "cristina_skin", "jessica_beauty", "vanessa_glow", "patricia_skin",
    "rosa_care", "elena_beauty", "diana_glow", "laura_skin", "marta_care",
    "jennifer_beauty", "claudia_glow", "silvia_skin", "beatriz_care", "ana_beauty",
    "karla_glow", "ximena_skin", "priya_care", "aisha_beauty", "yuki_glow",
    "mei_skin", "fatima_care", "amelia_beauty", "olivia_glow", "emma_skin",
    "charlotte_care", "mia_beauty", "harper_glow", "evelyn_skin", "abigail_care",
    "emily_beauty", "ella_glow", "scarlett_skin", "luna_care", "nora_beauty",
    "chloe_glow", "penelope_skin", "leila_care", "zoe_beauty", "lily_glow",
    "grace_skin", "victoria_beauty", "hannah_glow", "alice_skin", "user_gtm_01",
    "user_gtm_02", "user_gtm_03", "user_gtm_04", "user_gtm_05",
    "user_mex_01", "user_mex_02", "user_mex_03", "user_mex_04", "user_mex_05",
    "user_col_01", "user_col_02", "user_col_03", "user_col_04", "user_col_05",
    "user_per_01", "user_per_02", "user_per_03", "user_per_04", "user_per_05",
    "user_arg_01", "user_arg_02", "user_arg_03", "user_arg_04", "user_arg_05",
    "user_chi_01", "user_chi_02", "user_chi_03", "user_chi_04", "user_chi_05",
    "user_usa_01", "user_usa_02", "user_usa_03", "user_usa_04", "user_usa_05",
    "admin_beauty", "admin_hub",
]

COUNTRIES = ["Guatemala", "México", "Colombia", "Perú", "Argentina", "Chile", "España", "USA"]

# Dos entradas "" para que haya mas oportunidad en el random de que el usuario se escriba sin prefs
PREFS_OPTIONS = [
    "vegan|fragrance-free", "cruelty-free|organic", "budget|fragrance-free",
    "luxury|anti-aging", "natural|vegan", "korean-beauty|hydration",
    "clean-beauty|cruelty-free", "drugstore|budget", "vegan|cruelty-free|budget",
    "fragrance-free|sensitive", "", "",
]

ROUTINE_TEMPLATES = [
    ("Rutina mañana piel grasa", "morning", "acne-control", "acné|poros dilatados"),
    ("Rutina noche piel grasa", "night", "acne-control", "acné|manchas"),
    ("Rutina mañana piel seca", "morning", "hydration", "deshidratación"),
    ("Rutina noche piel seca", "night", "hydration", "deshidratación|envejecimiento"),
    ("Rutina anti-manchas", "both", "brightening", "manchas|envejecimiento"),
    ("Rutina anti-edad completa", "both", "anti-aging", "envejecimiento|ojeras"),
    ("Rutina piel sensible AM", "morning", "calming", "rojeces|deshidratación"),
    ("Rutina piel sensible PM", "night", "calming", "rojeces"),
    ("Rutina minimalista", "morning", "hydration", "deshidratación"),
    ("Rutina coreana 7 pasos", "both", "hydration", "deshidratación|poros dilatados"),
    ("Rutina acné hormonal", "both", "acne-control", "acné|manchas"),
    ("Rutina maquillaje natural", "morning", "glow", "manchas|poros dilatados"),
    ("Rutina verano SPF", "morning", "protection", "manchas|envejecimiento"),
    ("Rutina invierno hidratación", "both", "hydration", "deshidratación|rojeces"),
    ("Rutina iluminadora vitamina C", "morning", "brightening", "manchas|envejecimiento"),
]

# Banco de comentarios curados. El nivel se elige probabilísticamente; la calificación se muestrea
# dentro del rango del nivel para que el tono del comentario siempre coincida con la puntuación numérica.
REVIEW_TIERS = [
    {
        "weight": 0.60,
        "rating_range": (4.0, 5.0),
        "comments": [
            "Excelente producto, noté resultados desde la primera semana.",
            "Increíble textura, se absorbe perfectamente sin dejar residuo.",
            "Sin duda el mejor producto que he probado para mi tipo de piel.",
            "Cumple con todo lo que promete, lo recomiendo al cien por ciento.",
            "Mi piel se siente completamente diferente después de usarlo.",
            "Resultado visible en pocos días, la hidratación es impresionante.",
            "Lo uso cada mañana y no puedo imaginar mi rutina sin él.",
            "Superó mis expectativas; reducción notoria en el primer mes.",
            None,
        ],
    },
    {
        "weight": 0.25,
        "rating_range": (2.8, 3.9),
        "comments": [
            "Buen producto, aunque tardé varias semanas en ver resultados.",
            "Funciona bien, pero el precio me parece un poco elevado.",
            "Lo uso con regularidad, cumple su función básica sin sorpresas.",
            "Nada espectacular, pero hace lo que tiene que hacer.",
            "Textura agradable aunque el efecto podría durar más.",
            None,
        ],
    },
    {
        "weight": 0.15,
        "rating_range": (1.0, 2.7),
        "comments": [
            "No funcionó para mi tipo de piel, me causó algo de irritación.",
            "Me decepcionó bastante, esperaba mejores resultados.",
            "La textura es muy pesada para uso diario en piel grasa.",
            "No noté ningún cambio real después de un mes de uso constante.",
            "El olor es muy fuerte para mí, no lo volvería a comprar.",
            None,
        ],
    },
]

# mapean a cadenas de etiquetas escritas en Product.tags
TAG_MAP = {
    "Fragrance Free": "fragrance-free",
    "Hypoallergenic": "hypoallergenic",
    "Without Parabens": "paraben-free",
    "Gluten Free": "gluten-free",
    "Clean at Sephora": "clean-beauty",
    "Clean + Planet Positive": "clean-beauty",
    "Waterproof": "waterproof",
    "Long-wear": "long-wear",
    "Alcohol Free": "alcohol-free",
    "SPF": "spf",
}

# Señalan tipos de piel compatibles para SUITABLE_FOR
HIGHLIGHT_SKIN_MAP = {
    "Best for Dry Skin": ["Seca"],
    "Best for Oily Skin": ["Grasa"],
    "Best for Combination Skin": ["Mixta"],
    "Best for Normal Skin": ["Normal"],
    "Best for Dry, Combo, Normal Skin": ["Seca", "Mixta", "Normal"],
    "Best for Oily, Combo, Normal Skin": ["Grasa", "Mixta", "Normal"],
    "Hypoallergenic": ["Sensible"],
}

FINISH_MAP = {
    "Matte Finish": "matte",
    "Satin Finish": "satin",
    "Dewy Finish": "dewy",
    "High Shine Finish": "luminoso",
    "Natural Finish": "natural",
    "Luminous Finish": "luminoso",
    "Sheer Finish": "sheer",
}

KNOWN_INGREDIENT_BENEFITS = {
    "Niacinamide": "reduce poros|controla grasa|ilumina",
    "Glycerin": "humectante|hidratación",
    "Hyaluronic Acid": "hidratación profunda|rellena líneas finas",
    "Retinol": "estimula colágeno|reduce arrugas",
    "Vitamin C": "antioxidante|ilumina|reduce manchas",
    "Salicylic Acid": "exfolia|anti-acné|desbloquea poros",
    "Centella Asiatica": "calmante|cicatrizante",
    "Ceramide NP": "fortalece barrera|retiene hidratación",
    "Peptides": "estimula colágeno|firmeza",
    "Zinc": "controla sebo|anti-inflamatorio",
    "Panthenol": "hidratante|calmante|suavizante",
    "Tocopheryl Acetate": "antioxidante|protector",
    "Allantoin": "calmante|regenerador",
    "Caffeine": "antiinflamatorio|reduce ojeras|efecto drenante",
    "Squalane": "hidratante|emoliente|antioxidante",
    "Sodium Hyaluronate": "hidratación profunda|plumpea la piel",
}

# Secion 2: HELPERS
def random_date(start_year, end_year):
    start = date(start_year, 1, 1)
    return start + timedelta(days=random.randint(0, (date(end_year, 12, 31) - start).days))

def to_bool_str(value):
    return "true" if value else "false"

def clean_name(raw_string):
    return raw_string.strip().strip('"').strip("'")

def clean_ingredient(raw_name):
    cleaned = re.sub(r'\s*\([^)]*\)', '', raw_name)
    cleaned = re.sub(r'\s*\[[^\]]*\]', '', cleaned)
    cleaned = re.sub(r'\d+[\.,]?\d*\s*%', '', cleaned)
    cleaned = cleaned.strip(' .,;:/*•')
    if len(cleaned) > 1:
        cleaned = cleaned[0].upper() + cleaned[1:]
    return cleaned.strip()

def parse_list_field(raw_value):
    """Convierte el formato de lista Python que usa product_info.csv
    (columnas ingredients y highlights) a una lista Python real."""
    if not raw_value or raw_value.strip() in ('', '[]'):
        return []
    try:
        return list(ast.literal_eval(raw_value.strip()))
    except Exception:
        return []

def parse_ingredients(raw_value):
    """Devuelve la lista de ingredientes limpios desde la columna ingredients."""
    items = parse_list_field(raw_value)
    if not items:
        return []
    # Cada elemento de la lista es la cadena completa de ingredientes separados por coma
    joined_text = ', '.join(str(item) for item in items)
    return [clean_ingredient(part) for part in re.split(r',\s*', joined_text)]

def parse_size_ml(size_string):
    """Extrae el valor numérico en mL desde strings como '3.4 oz/ 100 mL'."""
    if not size_string:
        return ""
    match = re.search(r'([\d.]+)\s*m[lL]', size_string)
    if match:
        return str(round(float(match.group(1)), 1))
    match = re.search(r'([\d.]+)\s*oz', size_string, re.I)
    if match:
        return str(round(float(match.group(1)) * 29.57, 1))
    return ""

def map_category(primary, secondary, tertiary):
    """Traduce la taxonomía Sephora (primary, secondary, tertiary) a una categoría
    canónica del sistema. Devuelve None para productos fuera del scope (tools, gifts, velas)."""
    primary_lower = primary.lower()
    secondary_lower = secondary.lower()
    tertiary_lower = tertiary.lower()

    if primary_lower == "skincare":
        if "moisturizer" in secondary_lower or "moisturizer" in tertiary_lower: return "Hidratante"
        if "serum" in tertiary_lower or "face serum" in tertiary_lower: return "Sérum"
        if "treatment" in secondary_lower and "oil" in tertiary_lower: return "Sérum"
        if "treatment" in secondary_lower: return "Sérum"
        if "cleanser" in secondary_lower or "cleanser" in tertiary_lower or "wash" in tertiary_lower: return "Limpiador"
        if "eye" in secondary_lower: return "Contorno de Ojos"
        if "mask" in secondary_lower or "mask" in tertiary_lower: return "Mascarilla"
        if "sun" in secondary_lower or "sunscreen" in tertiary_lower: return "Protector Solar"
        if "toner" in secondary_lower or "essence" in tertiary_lower: return "Tónico"
        if "exfoliant" in secondary_lower or "peel" in secondary_lower: return "Exfoliante"
        if "lip" in tertiary_lower: return "Bálsamo Labial"
        return "Hidratante"

    elif primary_lower == "makeup":
        if "foundation" in tertiary_lower: return "Base de Maquillaje"
        if "bb cream" in tertiary_lower or "cc cream" in tertiary_lower or "tinted moisturizer" in tertiary_lower: return "BB Cream"
        if "primer" in tertiary_lower: return "Base de Maquillaje"
        if "concealer" in tertiary_lower: return "Corrector"
        if "lip balm" in tertiary_lower or "lip treatment" in tertiary_lower: return "Bálsamo Labial"
        if secondary_lower == "lip" or "lipstick" in tertiary_lower or "lip gloss" in tertiary_lower or "lip liner" in tertiary_lower: return "Labial"
        if "nail" in secondary_lower or "nail" in tertiary_lower: return "Esmalte de Uñas"
        return "Corrector"

    elif primary_lower == "hair":
        if "shampoo" in tertiary_lower: return "Champú"
        if "conditioner" in tertiary_lower: return "Acondicionador"
        if "shampoo" in secondary_lower: return "Champú"
        return "Acondicionador"

    elif primary_lower == "fragrance":
        return "Perfume"

    elif primary_lower == "bath & body":
        if "candle" in tertiary_lower: return None
        if "lotion" in tertiary_lower or "oil" in tertiary_lower or "butter" in tertiary_lower: return "Crema Corporal"
        if "wash" in tertiary_lower or "shower" in tertiary_lower or "gel" in tertiary_lower: return "Gel de Ducha"
        return "Crema Corporal"

    elif primary_lower == "mini size":
        if "perfume" in tertiary_lower or "rollerball" in tertiary_lower: return "Perfume"
        if "serum" in tertiary_lower: return "Sérum"
        if "moisturizer" in tertiary_lower: return "Hidratante"
        if "cleanser" in tertiary_lower: return "Limpiador"
        if "shampoo" in tertiary_lower: return "Champú"
        if "lip" in tertiary_lower: return "Labial"
        return None

    elif primary_lower == "men":
        if "moisturizer" in tertiary_lower: return "Hidratante"
        if "cleanser" in tertiary_lower or "wash" in tertiary_lower: return "Limpiador"
        if "serum" in tertiary_lower: return "Sérum"
        if "shampoo" in tertiary_lower: return "Champú"
        return "Hidratante"

    return None  # Tools & Brushes, Gifts -> excluidos

def skin_flags_from_highlights(highlights):
    """Devuelve el set de nombres de SkinType compatibles derivados de los highlights."""
    skin_types = set()
    for highlight in highlights:
        matched_skin_types = HIGHLIGHT_SKIN_MAP.get(highlight)
        if matched_skin_types:
            skin_types.update(matched_skin_types)
    return skin_types

def tags_from_highlights(highlights):
    """Devuelve string de tags separados por pipe filtrados por la whitelist TAG_MAP."""
    found_tags = set()
    for highlight in highlights:
        if highlight in TAG_MAP:
            found_tags.add(TAG_MAP[highlight])
    return "|".join(sorted(found_tags))

def finish_from_highlights(highlights, category):
    for highlight in highlights:
        if highlight in FINISH_MAP:
            return FINISH_MAP[highlight]
    if category in {"Base de Maquillaje", "BB Cream"}:
        return random.choice(["matte", "dewy", "satin", "natural"])
    if category == "Labial":
        return random.choice(["matte", "satin", "glossy"])
    if category == "Corrector":
        return random.choice(["matte", "luminoso", "satin", ""])
    return ""

def shade_from_row(category, variation_type, variation_value):
    if variation_type == "Color" and variation_value:
        return variation_value.strip()[:30]
    if category in {"Base de Maquillaje", "BB Cream", "Corrector"}:
        return random.choice(["10N", "20N", "25N", "30N", "Ivory", "Beige", "Sand", "Medium", ""])
    if category == "Labial":
        return random.choice(["", "Red Passion", "Nude Rose", "Berry", "Coral", ""])
    return ""

def sample_tiered_review():
    """Devuelve un par (rating, comentario) del banco de comentarios por tier."""
    weights = [tier["weight"] for tier in REVIEW_TIERS]
    chosen_tier  = random.choices(REVIEW_TIERS, weights=weights, k=1)[0]
    rating_min, rating_max = chosen_tier["rating_range"]
    rating = round(max(rating_min, min(rating_max, random.gauss((rating_min + rating_max) / 2, 0.4))), 1)
    return rating, random.choice(chosen_tier["comments"])

INGREDIENT_SKIP_WORDS = {
    "aqua", "parfum", "fragrance", "color", "colour", "may contain",
    "ingredients", "+/-", "nano", "and/or", "contains",
}

def is_valid_ingredient(name):
    if len(name) < 4 or len(name) > 45: return False
    if not re.match(r'^[A-Za-z]', name): return False
    if re.search(r'\bCI\s+\d', name, re.I): return False
    name_lower = name.lower()
    return not any(skip_word in name_lower for skip_word in INGREDIENT_SKIP_WORDS)

# Seccion 3: PIPELINE 
# Paso 1 — Parse product_info.csv
print("Paso 1: Parsing product_info.csv ...")
products = []
ingredient_freq = {}

with open(PRODUCT_CSV, encoding="utf-8") as f:
    for row in csv.DictReader(f):
        brand = clean_name(row.get("brand_name", ""))
        name = clean_name(row.get("product_name", ""))
        if not brand or not name:
            continue

        category = map_category(
            row.get("primary_category", "").strip(),
            row.get("secondary_category", "").strip(),
            row.get("tertiary_category", "").strip(),
        )
        if category is None:
            continue

        highlights = parse_list_field(row.get("highlights", ""))
        is_vegan = to_bool_str("Vegan" in highlights)
        is_cruelty_free = to_bool_str("Cruelty-Free" in highlights)
        tags = tags_from_highlights(highlights)
        skin_flags = skin_flags_from_highlights(highlights)

        raw_ingr = parse_ingredients(row.get("ingredients", ""))
        valid_ingr = []
        for ingr in raw_ingr:
            if is_valid_ingredient(ingr):
                valid_ingr.append(ingr)
                ingredient_freq[ingr] = ingredient_freq.get(ingr, 0) + 1

        rating_raw = row.get("rating", "").strip()
        rating = (
            float(rating_raw)
            if rating_raw
            else round(max(1.0, min(5.0, random.gauss(4.1, 0.4))), 1)
        )

        variation_type = row.get("variation_type", "").strip()
        variation_value = row.get("variation_value", "").strip()

        products.append({
            "name": name,
            "brand": brand,
            "category": category,
            "price": float(row.get("price_usd", 0) or 0),
            "size": parse_size_ml(row.get("size", "")),
            "rating": round(rating, 1),
            "isVegan": is_vegan,
            "isCrueltyFree": is_cruelty_free,
            "tags": tags,
            "launchDate": str(random_date(2015, 2024)),
            "finish": finish_from_highlights(highlights, category),
            "shade": shade_from_row(category, variation_type, variation_value),
            "description": f"{name} de {brand}. {category} para el cuidado diario.",
            "skin_flags": skin_flags,
            "ingredients": valid_ingr,
        })

# Duplicar por (name, brand) — clave en minúsculas
seen_keys = set()
unique_products = []
for p in products:
    key = (p["name"].lower().strip(), p["brand"].lower().strip())
    if key not in seen_keys:
        seen_keys.add(key)
        unique_products.append(p)
for pid, p in enumerate(unique_products, 1):
    p["productId"] = pid

print(f"{len(unique_products)} productos únicos")

# Paso 2 — Seleccionar top 1,210 ingredientes
print("Paso 2: Seleccionando ingredientes principales ...")
top_ingredients = [
    name for name, _ in sorted(
        {k: v for k, v in ingredient_freq.items() if is_valid_ingredient(k)}.items(),
        key=lambda x: -x[1],
    )[:1210]
]
top_ingredient_set = set(top_ingredients)
print(f"{len(top_ingredients)} ingredientes principales")

# Paso 3 — Seleccionar top 150 brands por cantidad de productos
print("Paso 3: Seleccionando top 150 marcas ...")
brand_count = {}
for p in unique_products:
    brand_count[p["brand"]] = brand_count.get(p["brand"], 0) + 1

selected_brands = sorted(brand_count, key=lambda br: -brand_count[br])[:150]
selected_brand_set = set(selected_brands)
print(f"{len(selected_brands)} marcas")

# Paso 4 — Eliminar productos cuya marca no pasó el filtro
before = len(unique_products)
unique_products = [p for p in unique_products if p["brand"] in selected_brand_set]
print(f"{len(unique_products)} productos después del filtro de marcas ({before - len(unique_products)} eliminados)")

# Paso 5 — Filtrar categorías e ingredientes huérfanos para garantizar grafo conexo
print("Paso 5: Filtrando nodos huérfanos ...")
used_categories = set()
used_ingredients = set()
for p in unique_products:
    used_categories.add(p["category"])
    valid_ingrs = [i for i in p["ingredients"] if i in top_ingredient_set][:8]
    used_ingredients.update(valid_ingrs)

before_cats = len(CANONICAL_CATEGORIES)
CANONICAL_CATEGORIES = [c for c in CANONICAL_CATEGORIES if c["name"] in used_categories]
print(f"Categorías: {before_cats - len(CANONICAL_CATEGORIES)} huérfanas eliminadas, quedan {len(CANONICAL_CATEGORIES)}")

before_ingrs = len(top_ingredients)
top_ingredients = [i for i in top_ingredients if i in used_ingredients]
top_ingredient_set = set(top_ingredients)
print(f"Ingredientes: {before_ingrs - len(top_ingredients)} huérfanos eliminados, quedan {len(top_ingredients)}")

# Paso 6 — Usuarios
print("Paso 6: Generando usuarios ...")
# Admins always get isPremium; the first 20 regular users also get it.
regular_users = [u for u in USERNAMES if not u.startswith("admin_")]
premium_set = set(regular_users[:20]) | {u for u in USERNAMES if u.startswith("admin_")}

users = [
    {
        "username":    uname,
        "email":       f"{uname}@beautymail.com",
        "password":    f"pass_{uname}_2026",
        "age":         random.randint(18, 55),
        "country":     random.choice(COUNTRIES),
        "preferences": random.choice(PREFS_OPTIONS),
        "role":        "admin" if uname.startswith("admin_") else "user",
        "isPremium":   to_bool_str(uname in premium_set),
    }
    for uname in USERNAMES
]
print(f"{len(users)} usuarios ({len(premium_set)} premium)")

# Paso 7 — Rutinas (1–5 por usuario)
print("Paso 7: Generando rutinas ...")
routines = []
routine_id = 1
for user in users:
    for tpl in random.sample(ROUTINE_TEMPLATES, random.randint(1, 5)):
        rname, tod, focus, concerns = tpl
        routines.append({
            "routineId":      routine_id,
            "name":           f"{rname} ({user['username'][:8]})",
            "timeOfDay":      tod,
            "skinFocus":      focus,
            "targetConcerns": concerns,
            "owner_username": user["username"],
        })
        routine_id += 1
print(f"{len(routines)} rutinas")

# Seccion 4: Escribir CSVs de nodos
print("\nPaso 8: Escribiendo CSVs de nodos ...")

with open(OUT / "products.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["productId","name","description","price","size","rating",
                "isVegan","isCrueltyFree","tags","launchDate","finish","shade"])
    for p in unique_products:
        w.writerow([p["productId"], p["name"], p["description"], p["price"], p["size"],
                    p["rating"], p["isVegan"], p["isCrueltyFree"], p["tags"],
                    p["launchDate"], p["finish"], p["shade"]])
print(f"products.csv: {len(unique_products)}")

written_brands = set()
with open(OUT / "brands.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["name","country","foundedYear","isLuxury","certifications","description"])
    for brand_name in selected_brands:
        if brand_name in written_brands:
            continue
        written_brands.add(brand_name)
        meta = BRAND_METADATA.get(brand_name)
        if meta:
            country, founded, luxury, certs = meta
        else:
            country, founded, luxury, certs = "USA", random.randint(1960, 2015), False, ""
        desc = (f"{brand_name} es una marca de belleza {'de lujo ' if luxury else ''}"
                f"fundada en {founded} en {country}.")
        w.writerow([brand_name, country, founded, to_bool_str(luxury), certs, desc])
print(f"brands.csv: {len(written_brands)}")

with open(OUT / "ingredients.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["name","concentration","benefits","warnings","phOptimal"])
    for ingr in top_ingredients:
        benefits = KNOWN_INGREDIENT_BENEFITS.get(ingr, "hidratación|cuidado de piel")
        warnings = "realizar patch test antes de uso" if random.random() < 0.25 else ""
        ph = f"{round(random.uniform(4.5,6.5),1)} - {round(random.uniform(6.0,8.0),1)}"
        w.writerow([ingr, round(random.uniform(0.5, 15.0), 1), benefits, warnings, ph])
print(f"ingredients.csv: {len(top_ingredients)}")

with open(OUT / "categories.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["name","description","isForMakeup","subcategories"])
    for cat in CANONICAL_CATEGORIES:
        w.writerow([cat["name"], cat["description"], cat["isForMakeup"], cat["subcategories"]])
print(f"categories.csv: {len(CANONICAL_CATEGORIES)}")

with open(OUT / "skintypes.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["name","description","characteristics","recommendedRoutine","avoidIngredients"])
    for st in SKIN_TYPES:
        w.writerow([st["name"], st["description"], st["characteristics"],
                    st["recommendedRoutine"], st["avoidIngredients"]])
print(f"skintypes.csv: {len(SKIN_TYPES)}")

with open(OUT / "skinconcerns.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["name","description","triggers","recommendedIngredients"])
    for sc in SKIN_CONCERNS:
        w.writerow([sc["name"], sc["description"], sc["triggers"], sc["recommendedIngredients"]])
print(f"skinconcerns.csv: {len(SKIN_CONCERNS)}")

with open(OUT / "users.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["username","email","password","age","country","preferences","role","isPremium"])
    for u in users:
        w.writerow([u["username"], u["email"], u["password"], u["age"],
                    u["country"], u["preferences"], u["role"], u["isPremium"]])
print(f"users.csv: {len(users)}")

with open(OUT / "routines.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["routineId","name","timeOfDay","description","skinFocus","targetConcerns"])
    for r in routines:
        w.writerow([r["routineId"], r["name"], r["timeOfDay"],
                    f"Rutina de cuidado de piel enfocada en {r['skinFocus']}.",
                    r["skinFocus"], r["targetConcerns"]])
print(f"routines.csv: {len(routines)}")

# Seccion 5: relaciones
print("\nPaso 9: Escribiendo CSVs de relaciones ...")
valid_cat_names = {c["name"] for c in CANONICAL_CATEGORIES}
valid_skin_names = {s["name"] for s in SKIN_TYPES}
valid_concern_names = {s["name"] for s in SKIN_CONCERNS}

with open(OUT / "rel_product_brand.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["productId","brandName","collectionName","isExclusive","since"])
    for p in unique_products:
        w.writerow([p["productId"], p["brand"], "", to_bool_str(random.random() < 0.05),
                    str(random_date(2010, 2023))])
print(f"rel_product_brand.csv: {len(unique_products)}")

with open(OUT / "rel_product_category.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["productId","categoryName","isBestseller","ranking","addedAt"])
    for p in unique_products:
        cat = p["category"] if p["category"] in valid_cat_names else "Hidratante"
        w.writerow([p["productId"], cat, to_bool_str(random.random() < 0.12),
                    random.randint(1, 50), str(random_date(2018, 2024))])
print(f"rel_product_category.csv: {len(unique_products)}")

ingr_count = 0
with open(OUT / "rel_product_ingredient.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["productId","ingredientName","percentage","position","isKeyIngredient","purpose"])
    for p in unique_products:
        valid = [i for i in p["ingredients"] if i in top_ingredient_set][:8]
        for pos, ingr in enumerate(valid, 1):
            w.writerow([p["productId"], ingr, round(random.uniform(0.1, 20.0), 1),
                        pos, to_bool_str(pos <= 3),
                        "activo principal" if pos == 1 else "ingrediente funcional"])
            ingr_count += 1
print(f"rel_product_ingredient.csv: {ingr_count}")

skintype_count = 0
with open(OUT / "rel_product_skintype.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["productId","skinTypeName","efficacyScore","dermatologistApproved","notes"])
    for p in unique_products:
        if p["category"] not in SUITABLE_FOR_CATEGORIES:
            continue
        flags = p["skin_flags"] or CATEGORY_SKINTYPE_DEFAULTS[p["category"]]
        for st in flags:
            if st in valid_skin_names:
                w.writerow([p["productId"], st, round(random.uniform(6.5, 9.5), 1),
                            to_bool_str(random.random() < 0.4), ""])
                skintype_count += 1
print(f"rel_product_skintype.csv: {skintype_count}")

cat_to_concerns = {}
for concern, cats in CONCERN_CATEGORY_AFFINITY.items():
    for cat in cats:
        cat_to_concerns.setdefault(cat, []).append(concern)

concern_count = 0
with open(OUT / "rel_product_skinconcern.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["productId","concernName","efficacyScore","clinicallyTested","resultsTimeWeeks"])
    for p in unique_products:
        matching = cat_to_concerns.get(p["category"], [])
        if not matching:
            continue
        for concern in random.sample(matching, min(random.randint(1, 2), len(matching))):
            w.writerow([p["productId"], concern, round(random.uniform(5.5, 9.0), 1),
                        to_bool_str(random.random() < 0.35), random.randint(2, 16)])
            concern_count += 1
print(f"rel_product_skinconcern.csv: {concern_count}")

user_skin_profiles = {
    u["username"]: {
        "skin_types": random.sample([s["name"] for s in SKIN_TYPES], random.randint(1, 2)),
        "concerns": random.sample([s["name"] for s in SKIN_CONCERNS], random.randint(1, 3)),
    }
    for u in users
}

with open(OUT / "rel_user_skintype.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["username","skinTypeName","confirmedAt","selfDiagnosed","sensitivity","area"])
    count = 0
    for u in users:
        for st in user_skin_profiles[u["username"]]["skin_types"]:
            w.writerow([u["username"], st, str(random_date(2022, 2025)),
                        to_bool_str(random.random() < 0.7), random.choice(["low","medium","high"]),
                        random.choice(["facial completo","zona T","mejillas",""])])
            count += 1
print(f"rel_user_skintype.csv: {count}")

with open(OUT / "rel_user_concern.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["username","concernName","severity","isPrimary","since"])
    count = 0
    for u in users:
        for i, concern in enumerate(user_skin_profiles[u["username"]]["concerns"]):
            w.writerow([u["username"], concern, random.randint(1, 5),
                        to_bool_str(i == 0), str(random_date(2020, 2024))])
            count += 1
print(f"rel_user_concern.csv: {count}")

# Reviews en 35% de productos
all_pids = [p["productId"] for p in unique_products]
reviewable_set = set(random.sample(all_pids, max(1, len(all_pids) * 35 // 100)))

seen_reviews = set()
reviews = []
for u in users:
    candidates = [pid for pid in all_pids if pid in reviewable_set]
    sample_size = min(random.randint(2, 8), len(candidates))
    for pid in random.sample(candidates, sample_size):
        key = (u["username"], pid)
        if key in seen_reviews:
            continue
        seen_reviews.add(key)
        rating, comment = sample_tiered_review()
        reviews.append({
            "username": u["username"],
            "productId": pid,
            "rating": rating,
            "comment": comment or "",
            "reviewDate": str(random_date(2023, 2025)),
            "wouldRecommend": to_bool_str(rating >= 3.5),
        })

with open(OUT / "rel_user_product_reviewed.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["username","productId","rating","comment","reviewDate","wouldRecommend"])
    for r in reviews:
        w.writerow([r["username"], r["productId"], r["rating"], r["comment"],
                    r["reviewDate"], r["wouldRecommend"]])
print(f"rel_user_product_reviewed.csv: {len(reviews)}")

seen_favs = set()
favorites = []
for u in users:
    for pid in random.sample(all_pids, min(random.randint(1, 6), len(all_pids))):
        key = (u["username"], pid)
        if key in seen_favs:
            continue
        seen_favs.add(key)
        favorites.append({
            "username": u["username"],
            "productId": pid,
            "addedAt": str(random_date(2023, 2025)),
            "notes": random.choice(["comprar en descuento", "probar próximo mes", "", ""]),
            "isPurchased": to_bool_str(random.random() < 0.4),
        })

with open(OUT / "rel_user_product_favorited.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["username","productId","addedAt","notes","isPurchased"])
    for fav in favorites:
        w.writerow([fav["username"], fav["productId"], fav["addedAt"],
                    fav["notes"], fav["isPurchased"]])
print(f"rel_user_product_favorited.csv: {len(favorites)}")

with open(OUT / "rel_user_routine.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["username","routineId","startedAt","isActive","frequency"])
    for r in routines:
        w.writerow([r["owner_username"], r["routineId"], str(random_date(2023, 2025)),
                    "true", random.choice(["daily","daily","weekly","occasionally"])])
print(f"rel_user_routine.csv: {len(routines)}")

cat_to_products = {}
for p in unique_products:
    cat_to_products.setdefault(p["category"], []).append(p["productId"])

morning_cats = ["Limpiador", "Tónico", "Sérum", "Hidratante", "Protector Solar"]
night_cats = ["Limpiador", "Tónico", "Sérum", "Hidratante", "Contorno de Ojos"]
STEP_NOTES = ["aplicar sobre piel limpia y seca", "masajear suavemente en círculos",
              "dejar absorber 5 minutos antes del siguiente paso", ""]

routine_product_count = 0
with open(OUT / "rel_routine_product.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["routineId","productId","step","notes","mandatory"])
    for r in routines:
        cats = (morning_cats if r["timeOfDay"] == "morning"
                else night_cats if r["timeOfDay"] == "night"
                else morning_cats + night_cats[:3])
        used = set()
        for step, cat in enumerate(cats[:5], 1):
            pids = cat_to_products.get(cat, [])
            if not pids:
                continue
            pid = random.choice(pids)
            if pid in used:
                continue
            used.add(pid)
            w.writerow([r["routineId"], pid, step,
                        random.choice(STEP_NOTES), to_bool_str(step <= 3)])
            routine_product_count += 1
print(f"el_routine_product.csv: {routine_product_count}")

# Resumen

total_nodes = (len(unique_products) + len(written_brands) + len(top_ingredients)
               + len(CANONICAL_CATEGORIES) + len(SKIN_TYPES) + len(SKIN_CONCERNS)
               + len(users) + len(routines))

print("\n" + "=" * 50)
print("RESUMEN")
print("=" * 50)
print(f"Products: {len(unique_products):>5}")
print(f"Brands: {len(written_brands):>5}")
print(f"Ingredients: {len(top_ingredients):>5}")
print(f"Categories: {len(CANONICAL_CATEGORIES):>5}")
print(f"SkinTypes: {len(SKIN_TYPES):>5}")
print(f"SkinConcerns: {len(SKIN_CONCERNS):>5}")
print(f"Users: {len(users):>5}")
print(f"Routines: {len(routines):>5}")
print(f"TOTAL NODES: {total_nodes:>5}")
print(f"\nOutput -> {OUT}")
