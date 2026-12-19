"""Recognise common printed field labels. Never guess or fill a student's values."""

import re
from dataclasses import dataclass

from rapidfuzz import fuzz

from .nlp import clean_text

GLOSSARY = [
    (
        "Student name",
        "student name|student s name|name of student|student's name|name of applicant|applicant name|candidate name|full name|name in full|name",
        "Write your full name as it appears on the official record requested by the form.",
    ),
    (
        "Father's name",
        "father name|father's name|name of father",
        "Enter your father's full name as recorded on the requested document.",
    ),
    (
        "Mother's name",
        "mother name|mother's name|name of mother",
        "Enter your mother's full name as recorded on the requested document.",
    ),
    (
        "Father's occupation",
        "father occupation|father's occupation|profession of father|father's profession",
        "Give the kind of work your father does. For example, teacher or driver.",
    ),
    (
        "Mother's occupation",
        "mother occupation|mother's occupation|mother's profession",
        "Give your mother's job or type of work.",
    ),
    (
        "Guardian name",
        "guardian name|guardian's name|name of guardian",
        "Give the full name of the person acting as your guardian.",
    ),
    (
        "Guardian occupation",
        "guardian occupation|guardian's occupation",
        "Give the type of work your guardian does.",
    ),
    (
        "Relationship",
        "relationship with student|relationship|relation with applicant|relationship to applicant",
        "State how this person is related to the applicant.",
    ),
    (
        "Date of birth",
        "dob|d o b|date of birth|birth date",
        "Copy your birth date from your record. Follow the date format printed on the form.",
    ),
    ("Place of birth", "place of birth|birthplace", "Write the city or place where you were born."),
    (
        "Father's CNIC",
        "father cnic|father's cnic|cnic of father",
        "Enter the father's identity card number only where explicitly requested.",
    ),
    (
        "CNIC or B-Form",
        "cnic|cnic no|cnic number|cnic b form|cnic b form no|b form|form b|national identity card number|student cnic",
        "Use the applicant's requested identity document. Copy its number with the formatting shown. Keep it private.",
    ),
    (
        "Passport number",
        "passport no|passport number",
        "Use the number printed on the passport if this field applies.",
    ),
    ("Gender", "gender|sex", "Use the choices and instructions printed on the form."),
    (
        "Nationality",
        "nationality|citizenship",
        "Write the citizenship shown on the requested identity document.",
    ),
    (
        "Domicile",
        "domicile|district of domicile",
        "Use the province or district from the domicile certificate as requested.",
    ),
    (
        "Blood group",
        "blood group|blood type",
        "Use a documented blood group. Leave it for verification if uncertain.",
    ),
    (
        "Registration number",
        "registration number|registration no|reg no|registration id|regn no|nust registration number",
        "Copy the identifier assigned during registration. Check the portal or offer letter.",
    ),
    (
        "Roll number",
        "roll no|roll number|rollno",
        "Use the roll number from the specified class or exam record.",
    ),
    (
        "CMS ID",
        "cms id|cms number|cms no|student id|student id no",
        "Copy the student identifier assigned by the university.",
    ),
    (
        "Programme",
        "program|programme|degree program|degree programme|degree|discipline|course applied for",
        "Write or select the exact degree or programme title shown in your application.",
    ),
    ("Department", "department|dept", "Use the official name of your academic department."),
    (
        "Batch",
        "batch|entry year|session|year of admission",
        "Enter the intake or academic session that applies to you.",
    ),
    (
        "Semester",
        "semester|current semester",
        "Give your semester number for the period requested.",
    ),
    ("Section", "section|class section", "Copy the section assigned to your class."),
    (
        "CGPA",
        "cgpa|cumulative gpa|gpa",
        "Use the value from your academic record and the requested scale.",
    ),
    (
        "Total marks",
        "total marks|maximum marks",
        "Enter the maximum possible marks in the specified exam.",
    ),
    (
        "Obtained marks",
        "marks obtained|obtained marks",
        "Enter the marks you earned, exactly as shown on the result card.",
    ),
    (
        "Percentage",
        "percentage|marks percentage",
        "Use the percentage for the exam or qualification specified.",
    ),
    (
        "Board",
        "board|examining board|board university",
        "Name the organisation that awarded the qualification.",
    ),
    (
        "Permanent address",
        "permanent address|permanent home address",
        "Write your long-term home address, including the city and postal code if requested.",
    ),
    (
        "Current address",
        "current address|present address|mailing address|postal address|address for correspondence|residential address|address",
        "Give the address requested for residence or correspondence.",
    ),
    (
        "Phone number",
        "mobile no|mobile number|mobile|cell no|phone|phone no|phone number|telephone|contact number|contact no|whatsapp number",
        "Provide a working number and use the country or area code if requested.",
    ),
    (
        "Email",
        "email|email address|e mail|e mail address|email id",
        "Use an email account you check regularly.",
    ),
    (
        "Emergency contact",
        "emergency contact|emergency contact number|emergency contact no|emergency phone",
        "Give the requested details of someone who can be reached in an emergency, with their permission.",
    ),
    (
        "Monthly income",
        "monthly income|family income|monthly family income|father's monthly income",
        "Use the amount and currency for the named person or household and the period shown. Check the supporting records.",
    ),
    (
        "Annual income",
        "annual income|annual family income",
        "Use yearly income for the household or person named on the form.",
    ),
    (
        "Photograph",
        "photograph|photo|passport size photograph|paste photograph",
        "Check the printed size, background and attachment instructions for the photograph.",
    ),
    (
        "Parent or guardian signature",
        "guardian signature|signature of guardian|father's signature|parent signature|parent guardian signature|signature of parent guardian",
        "The named parent or guardian should sign their own line.",
    ),
    (
        "Student signature",
        "student signature|applicant signature|signature of applicant|signature of student|candidate signature|signature",
        "Check who is named on the signature line. Only that person should sign.",
    ),
    (
        "Date",
        "date|application date|date of application|date of submission",
        "Use the date of the event named beside this field and follow the printed format.",
    ),
    (
        "Checkbox instruction",
        "tick one|select one|tick the appropriate box|tick as applicable|check one|select only one",
        "Read the choices carefully and mark only the applicable option according to the instruction.",
    ),
    (
        "Declaration",
        "declaration|undertaking",
        "Read the statement and check the details before signing or accepting it.",
    ),
    (
        "For office use only",
        "for office use only|office use only",
        "Leave this section for the authorised office.",
    ),
]
LABELS = {
    clean_text(alias): (title, help_text)
    for title, aliases, help_text in GLOSSARY
    for alias in aliases.split("|")
}


@dataclass(frozen=True)
class Field:
    label: str
    explanation: str
    confidence: float
    uncertain: bool
    line: int


def match_label(line, confidence=1.0, number=1):
    # Only the prefix is used. Never copy names, identifiers or filled-in values
    # to the explanation, even when the input has no delimiter.
    prefix = re.split(r"[:：=_|…]|\s+\.{2,}", line, 1)[0]
    prefix = re.sub(r"^\s*(?:\(?\d+[.)-]?\s+|[a-zA-Z][.)]\s+)", "", prefix)
    label = clean_text(prefix)
    if not label or len(label) > 58:
        return None
    target = LABELS.get(label)
    tentative = False
    if target is None:
        # OCR sometimes omits a space. Fuzzy hits are always marked for review.
        if len(label) < 6:
            return None
        best = max(LABELS, key=lambda v: fuzz.ratio(label.replace(" ", ""), v.replace(" ", "")))
        if fuzz.ratio(label.replace(" ", ""), best.replace(" ", "")) < 90:
            return None
        target = LABELS[best]
        tentative = True
    title, hint = target
    return Field(title, hint, float(confidence), tentative or confidence < 0.80, number)


def explain_lines(lines):
    found = []
    for number, (line, score) in enumerate(lines, 1):
        for part in re.split(r"\t|\s{4,}", line):
            hit = match_label(part, score, number)
            if hit:
                found.append(hit)
    return tuple(found)
