"""Pedagogical engine for LinguaBloom Academy.

Offline-first original practice content, language-specific activity templates, and an
optional local Ollama generator. External exam links are references only; copyrighted
exam papers are never copied into the built-in bank.
"""
from __future__ import annotations

import json
import logging
import os
import random
import urllib.error
import urllib.request
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/pedagogy", tags=["pedagogy"])
logger = logging.getLogger(__name__)

LEVELS = {"A1", "A2", "B1", "B2", "C1", "C2", "beginner", "primary", "secondary", "be_pc"}
LANGUAGE_METHODS: dict[str, dict[str, Any]] = {
    "en": {"name": "English", "skills": ["vocabulary", "grammar", "reading", "listening", "writing", "speaking"], "method": "Short contextual examples, spaced vocabulary, grammar in sentences, comprehension and guided production."},
    "fr": {"name": "Français", "skills": ["vocabulaire", "grammaire", "lecture", "écoute", "orthographe", "rédaction", "oral"], "method": "Conjugaison et accords en contexte, compréhension, dictée et production écrite guidée."},
    "es": {"name": "Español", "skills": ["vocabulario", "gramática", "lectura", "escucha", "escritura", "oral"], "method": "Vocabulario contextual, conjugación, comprensión y diálogos progresivos."},
    "zh": {"name": "中文 / Mandarin", "skills": ["caractère", "signification", "pinyin", "tons", "reconnaissance", "écriture", "phrase"], "method": "Pour chaque caractère : forme, sens, pinyin, ton, exemple, reconnaissance et rappel écrit. L'écriture manuscrite est saisie ou auto-évaluée; l'application ne prétend pas reconnaître le tracé sans outil spécialisé."},
    "ja": {"name": "日本語", "skills": ["hiragana", "katakana", "kanji", "sens", "lecture", "écriture"], "method": "Distinguer kana et kanji, apprendre lecture et sens, puis pratiquer rappel et phrases."},
    "ko": {"name": "한국어", "skills": ["hangeul", "syllabes", "vocabulaire", "lecture", "écriture"], "method": "Composer les blocs syllabiques du hangeul, prononcer, lire et écrire des mots."},
    "ar": {"name": "العربية", "skills": ["alphabet", "formes liées", "voyelles", "lecture", "écriture"], "method": "Lire de droite à gauche, reconnaître les formes contextuelles et pratiquer les lettres liées."},
    "ru": {"name": "Русский", "skills": ["cyrillique", "prononciation", "vocabulaire", "grammaire", "lecture"], "method": "Apprendre l'alphabet cyrillique, les sons, puis déclinaisons et phrases graduées."},
    "pt": {"name": "Português", "skills": ["vocabulário", "gramática", "leitura", "escuta", "escrita"], "method": "Vocabulaire contextualisé, conjugaison et compréhension progressive."},
    "de": {"name": "Deutsch", "skills": ["Wortschatz", "Grammatik", "Lesen", "Hören", "Schreiben"], "method": "Vocabulaire en contexte, ordre des mots, genres et cas dans des phrases."},
}

EXAM_RESOURCES = [
    {"id":"delf-fei", "language_code":"fr", "name":"France Éducation international — DELF/DALF/TCF examples", "url":"https://www.france-education-international.fr/", "kind":"official_examples", "reuse":"Lire les conditions de chaque document; lien seulement, ne pas recopier sans autorisation.", "levels":["A1","A2","B1","B2","C1","C2"]},
    {"id":"dele-cervantes", "language_code":"es", "name":"Instituto Cervantes — DELE exam preparation", "url":"https://examenes.cervantes.es/", "kind":"official_examples", "reuse":"Vérifier la licence et les conditions par document; lien seulement par défaut.", "levels":["A1","A2","B1","B2","C1","C2"]},
    {"id":"cambridge-english", "language_code":"en", "name":"Cambridge English — preparation and sample papers", "url":"https://www.cambridgeenglish.org/exams-and-tests/", "kind":"official_examples", "reuse":"Respecter les droits et conditions d'utilisation de chaque ressource.", "levels":["A1","A2","B1","B2","C1","C2"]},
    {"id":"hsk-chinese", "language_code":"zh", "name":"Chinese Test / HSK — official information", "url":"https://www.chinesetest.cn/", "kind":"official_reference", "reuse":"Utiliser le site comme référence; les questions intégrées ci-dessous sont originales.", "levels":["A1","A2","B1","B2"]},
    {"id":"goethe", "language_code":"de", "name":"Goethe-Institut — German exam practice", "url":"https://www.goethe.de/", "kind":"official_examples", "reuse":"Vérifier les conditions du document avant toute reproduction.", "levels":["A1","A2","B1","B2","C1","C2"]},
]

# Original questions authored for this app, not copied from external exam papers.
BANK: dict[str, list[dict[str, Any]]] = {
 "en": [
  {"level":"A1","skill":"vocabulary","question":"Choose the correct meaning of 'apple'.","options":["Une pomme","Une maison","Un livre"],"answer":"Une pomme","explanation":"'Apple' signifie « pomme » en français.","source":"original"},
  {"level":"A1","skill":"grammar","question":"Complete: She ___ a student.","options":["am","is","are"],"answer":"is","explanation":"Avec « she », on utilise « is » au présent du verbe be.","source":"original"},
  {"level":"A2","skill":"grammar","question":"Yesterday, we ___ to school.","options":["go","went","gone"],"answer":"went","explanation":"« Yesterday » indique le passé; le prétérit de go est went.","source":"original"},
  {"level":"B1","skill":"grammar","question":"If I had more time, I ___ another language.","options":["learn","would learn","will learned"],"answer":"would learn","explanation":"Le second conditionnel utilise if + prétérit, puis would + base verbale.","source":"original"},
  {"level":"B2","skill":"grammar","question":"The report ___ yesterday.","options":["published","was published","has publish"],"answer":"was published","explanation":"Le passif au prétérit se forme avec was/were + participe passé.","source":"original"},
  {"level":"C1","skill":"register","question":"Choose the most formal alternative to “kids”.","options":["children","little ones","youngsters"],"answer":"children","explanation":"Children convient généralement mieux à un registre formel ou académique.","source":"original"},
  {"level":"C2","skill":"idiom","question":"“To get the ball rolling” means to…","options":["start an activity","stop a project","change the rules"],"answer":"start an activity","explanation":"Cette expression signifie commencer une activité ou lancer un projet.","source":"original"},
 ],
 "fr": [
  {"level":"A1","skill":"vocabulaire","question":"Que signifie « bonjour » en anglais ?","options":["Good morning / Hello","Good night","Goodbye"],"answer":"Good morning / Hello","explanation":"« Bonjour » s'emploie pour saluer pendant la journée.","source":"original"},
  {"level":"A1","skill":"grammaire","question":"Complète : Nous ___ à l'école.","options":["suis","sommes","êtes"],"answer":"sommes","explanation":"Avec « nous », le verbe être se conjugue « nous sommes ».","source":"original"},
  {"level":"A2","skill":"orthographe","question":"Choisis la phrase correctement accordée.","options":["Les filles sont arrivées.","Les filles sont arrivé.","Les filles est arrivées."],"answer":"Les filles sont arrivées.","explanation":"Avec être, le participe passé s'accorde avec le sujet féminin pluriel.","source":"original"},
  {"level":"B1","skill":"grammaire","question":"Si j'avais étudié, je ___ mieux réussi.","options":["aurais","avais","ai"],"answer":"aurais","explanation":"La phrase exprime une condition passée irréelle : si + plus-que-parfait, conditionnel passé.","source":"original"},
  {"level":"B2","skill":"grammaire","question":"Bien qu'elle ___ fatiguée, elle continue.","options":["est","soit","sera"],"answer":"soit","explanation":"Bien que est suivi du subjonctif : bien qu'elle soit fatiguée.","source":"original"},
  {"level":"C1","skill":"registre","question":"Quelle formulation exprime une conclusion prudente ?","options":["Cela prouve tout.","Les données suggèrent une tendance.","C'est toujours vrai."],"answer":"Les données suggèrent une tendance.","explanation":"Cette formulation indique une conclusion proportionnée aux éléments disponibles.","source":"original"},
  {"level":"C2","skill":"style","question":"La répétition d'un même mot au début de plusieurs phrases est une…","options":["anaphore","métaphore","litote"],"answer":"anaphore","explanation":"L'anaphore est une répétition en tête de segments successifs.","source":"original"},
 ],
 "es": [
  {"level":"A1","skill":"vocabulario","question":"¿Qué significa « gracias » en francés?","options":["Merci","Bonjour","Au revoir"],"answer":"Merci","explanation":"« Gracias » significa « merci ».","source":"original"},
  {"level":"A1","skill":"gramática","question":"Completa: Yo ___ estudiante.","options":["soy","eres","son"],"answer":"soy","explanation":"Avec « yo », le verbe ser se conjugue « soy ».","source":"original"},
  {"level":"A2","skill":"gramática","question":"Ayer nosotros ___ al mercado.","options":["vamos","fuimos","iremos"],"answer":"fuimos","explanation":"« Ayer » appelle ici le passé simple de ir : fuimos.","source":"original"},
  {"level":"B1","skill":"gramática","question":"Si tuviera tiempo, ___ más idiomas.","options":["estudio","estudiaría","estudié"],"answer":"estudiaría","explanation":"La segunda condicional usa si + imperfecto de subjuntivo y condicional.","source":"original"},
  {"level":"B2","skill":"gramática","question":"Espero que ella ___ pronto.","options":["viene","venga","vino"],"answer":"venga","explanation":"Después de espero que se usa el subjuntivo para expresar deseo o expectativa.","source":"original"},
  {"level":"C1","skill":"registro","question":"¿Qué frase presenta una conclusión prudente?","options":["Esto siempre demuestra todo.","Los datos sugieren una tendencia.","No existe ninguna duda."],"answer":"Los datos sugieren una tendencia.","explanation":"La formulación matiza la conclusión y no exagera la evidencia.","source":"original"},
  {"level":"C2","skill":"retórica","question":"La repetición al inicio de varias frases se llama…","options":["anáfora","hipérbole","metonimia"],"answer":"anáfora","explanation":"La anáfora repite una palabra o expresión al comienzo de segmentos sucesivos.","source":"original"},
 ],
 "zh": [
  {"level":"A1","skill":"caractère et sens","question":"Que signifie le caractère 人 ?","options":["Personne / être humain","Eau","Montagne"],"answer":"Personne / être humain","explanation":"人 signifie personne ou être humain. Pinyin : rén, 2e ton. Trace les deux traits dans l'ordre appris puis écris 人 de mémoire.","character":"人","pinyin":"rén","meaning":"personne; être humain","stroke_count":2,"source":"original"},
  {"level":"A1","skill":"caractère et sens","question":"Associe 水 à son sens.","options":["Eau","Feu","Bois"],"answer":"Eau","explanation":"水 signifie eau. Pinyin : shuǐ, 3e ton. Observe la forme, prononce le mot et écris le caractère plusieurs fois.","character":"水","pinyin":"shuǐ","meaning":"eau","stroke_count":4,"source":"original"},
  {"level":"A1","skill":"vocabulaire","question":"Quel mot signifie « élève / étudiant » ?","options":["学生 (xuésheng)","老师 (lǎoshī)","朋友 (péngyou)"],"answer":"学生 (xuésheng)","explanation":"学生 signifie élève/étudiant; 老师 signifie professeur et 朋友 signifie ami.","character":"学生","pinyin":"xuésheng","meaning":"élève; étudiant","source":"original"},
  {"level":"A1","skill":"phrase","question":"Que signifie 你好 (nǐ hǎo) ?","options":["Bonjour","Merci","Au revoir"],"answer":"Bonjour","explanation":"你好 est une salutation courante : nǐ (3e ton) + hǎo (3e ton, souvent réalisé avec changement de ton en parole).","character":"你好","pinyin":"nǐ hǎo","meaning":"bonjour","source":"original"},
 ],
 "ja": [
  {"level":"A1","skill":"kana","question":"Que représente あ en hiragana ?","options":["Le son a","Le son ka","Le son mi"],"answer":"Le son a","explanation":"あ se lit « a ». Entraîne la reconnaissance puis l'écriture.","source":"original"},
 ],
 "ko": [
  {"level":"A1","skill":"hangeul","question":"Quelle syllabe représente 한 ?","options":["han","dal","min"],"answer":"han","explanation":"한 se compose de ㅎ (h), ㅏ (a) et ㄴ (n) dans un bloc syllabique.","source":"original"},
 ],
 "de": [
  {"level":"A1","skill":"Wortschatz","question":"Was bedeutet „Guten Morgen“?","options":["Bonjour le matin","Bonne nuit","Au revoir"],"answer":"Bonjour le matin","explanation":"« Guten Morgen » est une salutation utilisée le matin.","source":"original"},
 ],
 "pt": [
  {"level":"A1","skill":"vocabulário","question":"Que signifie « obrigado » en français ?","options":["Merci","Pardon","Bonsoir"],"answer":"Merci","explanation":"« Obrigado » est généralement dit par un locuteur masculin; « obrigada » par une locutrice.","source":"original"},
 ],
 "ar": [
  {"level":"A1","skill":"alphabet","question":"Dans quel sens l'arabe s'écrit-il habituellement ?","options":["De droite à gauche","De gauche à droite","De haut en bas"],"answer":"De droite à gauche","explanation":"L'arabe se lit et s'écrit de droite à gauche; les formes de lettres peuvent changer selon leur position.","source":"original"},
 ],
 "ru": [
  {"level":"A1","skill":"alphabet","question":"Quelle lettre cyrillique correspond au son « m » ?","options":["М","Р","Н"],"answer":"М","explanation":"М se prononce comme m dans beaucoup de mots russes; Р se prononce r et Н se prononce n.","source":"original"},
 ],
}

class GenerateRequest(BaseModel):
    language_code: str = Field(min_length=2, max_length=12)
    level: str = "A1"
    skill: str = "mixed"
    count: int = Field(default=5, ge=1, le=12)
    topic: str = Field(default="everyday life", max_length=160)
    learner_language: str = "fr"
    wrong_answers: list[str] = Field(default_factory=list, max_length=20)
    use_local_ai: bool = False

class GradeRequest(BaseModel):
    language_code: str
    question: dict[str, Any]
    answer: str = Field(max_length=2000)

def _level_rank(level: str) -> int:
    return {"A1":1,"A2":2,"B1":3,"B2":4,"C1":5,"C2":6,"beginner":1,"primary":1,"secondary":2,"be_pc":2}.get(level.lower(),1)

def _local_ai(req: GenerateRequest) -> list[dict[str, Any]] | None:
    """Ask Ollama for original questions; retry invalid JSON/schema output before offline fallback."""
    endpoint = os.getenv("LUCKY_OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
    model = os.getenv("LUCKY_PEDAGOGY_MODEL", "qwen2.5:1.5b")
    method = LANGUAGE_METHODS.get(req.language_code, {"name": req.language_code, "method": "Progressive vocabulary and sentence practice."})
    output_language = {
        "fr": "French. Write the question, all options, answer and explanation entirely in French.",
        "en": "English. Write the question, all options, answer and explanation entirely in English.",
        "es": "Spanish. Write the question, all options, answer and explanation entirely in Spanish.",
        "de": "German. Write the question, all options, answer and explanation entirely in German.",
        "pt": "Portuguese. Write the question, all options, answer and explanation entirely in Portuguese.",
        "zh": "Simplified Chinese. Use natural Chinese characters and include accurate pinyin and meaning.",
        "ja": "Japanese. Use natural Japanese writing.",
        "ko": "Korean. Use natural Korean and Hangul.",
        "ar": "Arabic. Use natural Arabic script, right-to-left.",
        "ru": "Russian. Use natural Russian and Cyrillic.",
    }.get(req.language_code, method["name"])
    prompt = {
        "role": "You are a careful professional language teacher and original assessment author.",
        "target_language": method["name"],
        "mandatory_output_language": output_language,
        "learner_language": req.learner_language,
        "level": req.level,
        "skill": req.skill,
        "topic": req.topic,
        "method": method["method"],
        "learner_difficulties": req.wrong_answers,
        "count": req.count,
        "requirements": [
            "Create original questions; never claim they are official exam questions.",
            "Match the CEFR level and the requested skill and topic.",
            "Return one JSON object with a questions array and no markdown.",
            "Each question needs question, options (3 or 4 short strings), answer (exactly one option), explanation and skill.",
            "Use natural, correct target-language grammar and spelling.",
            "For Mandarin, include pinyin and meaning; do not invent character stroke data.",
            "Do not translate the target-language question into the learner language.",
        ],
    }
    for attempt in range(3):
        attempt_prompt = dict(prompt)
        if attempt:
            attempt_prompt["repair_instruction"] = (
                "The previous response did not satisfy the required question schema. "
                "Try again. Return a complete JSON object with a non-empty questions array. "
                "Ensure options is a list of at least three strings and answer exactly matches one option. "
                f"Use {output_language}"
            )
        payload = json.dumps({
            "model": model,
            "prompt": json.dumps(attempt_prompt, ensure_ascii=False),
            "stream": False,
            "format": "json",
            "options": {"num_predict": 1536, "temperature": 0.0},
        }, ensure_ascii=False).encode()
        request = urllib.request.Request(endpoint, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                data = json.loads(response.read().decode())
            raw = data.get("response", "")
            if isinstance(raw, (dict, list)):
                parsed = raw
            else:
                raw = str(raw).strip()
                if raw.startswith("```"):
                    raw = raw.split("\n", 1)[-1]
                    if raw.endswith("```"):
                        raw = raw[:-3].strip()
                parsed = json.loads(raw)
        except (OSError, ValueError, KeyError, TypeError, urllib.error.URLError, TimeoutError) as exc:
            logger.warning("Local model attempt %s failed for %s (%s)", attempt + 1, req.language_code, type(exc).__name__)
            continue

        if isinstance(parsed, dict):
            if isinstance(parsed.get("questions"), list):
                candidates = parsed["questions"]
            elif parsed.get("question"):
                candidates = [parsed]
            else:
                candidates = []
        elif isinstance(parsed, list):
            candidates = parsed
        else:
            candidates = []

        valid: list[dict[str, Any]] = []
        for item in candidates[:req.count]:
            if not isinstance(item, dict):
                continue
            question = str(item.get("question", "")).strip()
            options = item.get("options", item.get("choices", []))
            answer = str(item.get("answer", item.get("correct_answer", ""))).strip()
            if isinstance(options, str):
                options = [part.strip() for part in options.split("|") if part.strip()]
            if not isinstance(options, list):
                continue
            options = [str(option).strip() for option in options if str(option).strip()]
            matching = next((option for option in options if option.casefold() == answer.casefold()), None)
            if matching:
                answer = matching
            explanation = str(item.get("explanation", "")).strip()
            if not question or not (3 <= len(options) <= 5) or answer not in options or not explanation:
                continue
            normalized = dict(item)
            normalized.update({
                "question": question,
                "options": options,
                "answer": answer,
                "explanation": explanation,
                "skill": str(item.get("skill") or req.skill),
                "source": "ai_generated_unverified",
            })
            if req.language_code == "zh" and not all(normalized.get(key) for key in ("pinyin", "meaning")):
                continue
            valid.append(normalized)
        if valid:
            return valid
        logger.warning("Local model attempt %s returned no schema-valid questions for language=%s level=%s; response preview=%r",
                       attempt + 1, req.language_code, req.level, str(data.get("response", ""))[:300])
    return None

def generate_questions(req: GenerateRequest) -> dict[str, Any]:
    code=req.language_code.lower()
    if req.level not in LEVELS:
        raise HTTPException(422, "Niveau invalide. Choisissez A1–C2, débutant, primaire, secondaire ou BEPC.")
    method=LANGUAGE_METHODS.get(code, {"name":code,"skills":["vocabulaire","grammaire","lecture","écriture"],"method":"Vocabulaire contextualisé, exemples courts, rappel actif et révision espacée."})
    generated=_local_ai(req) if req.use_local_ai else None
    bank=BANK.get(code, [])
    eligible=[q for q in bank if _level_rank(q.get("level","A1")) <= _level_rank(req.level)]
    # Start with questions authored for the selected level, then use earlier
    # levels for spaced review. This prevents a C1/C2 learner getting only A1 items.
    exact=[q for q in bank if q.get("level","A1").lower()==req.level.lower()]
    if exact:
        eligible=exact+[q for q in eligible if q not in exact]
    # Keep at least a small valid exercise set for supported starter languages.
    if not generated:
        pool=eligible or bank
        if not pool:
            pool=[{"level":req.level,"skill":req.skill if req.skill!="mixed" else method["skills"][0],
                   "question":f"Crée une phrase simple dans la langue {method['name']} avec le thème « {req.topic} ».",
                   "options":["Je peux le faire","Je ne sais pas encore","Je veux un exemple"],"answer":"Je peux le faire",
                   "explanation":"Exercice de démarrage original : écris ensuite ta propre phrase et compare-la à un exemple fiable.",
                   "source":"original_template","writing_prompt":"Écris une phrase puis demande une correction au professeur."}]
        rng=random.Random(f"{code}|{req.level}|{req.skill}|{req.topic}|{','.join(req.wrong_answers)}")
        generated=[dict(q) for q in (pool if len(pool)>=req.count else pool* ((req.count+len(pool)-1)//len(pool)))[:req.count]]
        if code=="zh":
            for q in generated:
                q.setdefault("writing_prompt",f"Écris {q.get('character', 'le caractère étudié')} de mémoire, puis compare les traits avec le modèle.")
    return {"language_code":code,"language":method["name"],"level":req.level,"skill":req.skill,
            "teaching_method":method["method"],"questions":generated[:req.count],
            "generator":"ollama_local" if generated and generated[0].get("source")=="ai_generated_unverified" else "reviewed_original_bank_or_template",
            "ai_status":"generated_unverified" if generated and generated[0].get("source")=="ai_generated_unverified" else "fallback_offline",
            "quality_note":"Les questions IA sont vérifiées au format et à la cohérence de réponse, mais restent à réviser par un enseignant avant un examen noté.",
            "exam_resources":[x for x in EXAM_RESOURCES if x["language_code"]==code]}

@router.get("/languages")
def pedagogy_languages():
    return {"items":[{"code":code,**method,"available_in_question_bank":code in BANK} for code,method in LANGUAGE_METHODS.items()],
            "supported_question_banks":sorted(BANK.keys()),"note":"Le catalogue de langues ne signifie pas que toutes possèdent un cours complet."}

@router.get("/exam-resources")
def exam_resources(language_code: str | None = None):
    items=EXAM_RESOURCES if not language_code else [x for x in EXAM_RESOURCES if x["language_code"]==language_code.lower()]
    return {"items":items,"policy":"Liens vers des ressources officielles; aucune reproduction de sujets protégés sans autorisation."}

@router.post("/generate")
def generate(req: GenerateRequest):
    return generate_questions(req)

@router.post("/grade")
def grade(req: GradeRequest):
    question=req.question
    expected=str(question.get("answer","")).strip()
    submitted=req.answer.strip()
    if not expected:
        raise HTTPException(422,"Cette question ne contient pas de réponse de référence.")
    # For Chinese and other logographic/script exercises, normalize Unicode but do not
    # pretend to assess handwriting or pronunciation from plain text.
    normalize=lambda s:" ".join(s.casefold().split())
    correct=normalize(submitted)==normalize(expected)
    return {"correct":correct,"expected_answer":expected,"explanation":str(question.get("explanation","")),
            "feedback":"Bonne réponse !" if correct else "Pas encore. Lis l'explication puis réessaie.",
            "assessment_limit":"La saisie de texte vérifie le contenu, pas la qualité du tracé manuscrit ni la prononciation."}
