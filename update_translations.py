from pathlib import Path
from io import BytesIO

from babel.messages.pofile import read_po, write_po

BASE_DIR = Path(__file__).resolve().parent
TRANSLATION_DIR = BASE_DIR / "app" / "translations"


# English message ID: (Bengali translation, Hindi translation)
TRANSLATIONS = {
    "Toggle navigation": (
        "নেভিগেশন খুলুন বা বন্ধ করুন",
        "नेविगेशन खोलें या बंद करें",
    ),
    "Profile": (
        "প্রোফাইল",
        "प्रोफ़ाइल",
    ),
    "My Profile": (
        "আমার প্রোফাইল",
        "मेरी प्रोफ़ाइल",
    ),
    "Change Password": (
        "পাসওয়ার্ড পরিবর্তন",
        "पासवर्ड बदलें",
    ),
    "Logout": (
        "লগআউট",
        "लॉगआउट",
    ),
    "About Us": (
        "আমাদের সম্পর্কে",
        "हमारे बारे में",
    ),
    "Contact Us": (
        "যোগাযোগ করুন",
        "संपर्क करें",
    ),
    "LIBRARY MENU": (
        "গ্রন্থাগার মেনু",
        "पुस्तकालय मेनू",
    ),
    "Close": (
        "বন্ধ করুন",
        "बंद करें",
    ),
    "Dashboard": (
        "ড্যাশবোর্ড",
        "डैशबोर्ड",
    ),
    "Books": (
        "বইসমূহ",
        "पुस्तकें",
    ),
    "Members": (
        "সদস্যবৃন্দ",
        "सदस्य",
    ),
    "Issued Books": (
        "ইস্যু করা বই",
        "जारी पुस्तकें",
    ),
    "Issue Book": (
        "বই ইস্যু করুন",
        "पुस्तक जारी करें",
    ),
    "Users": (
        "ব্যবহারকারীগণ",
        "उपयोगकर्ता",
    ),
    "Categories": (
        "বিভাগসমূহ",
        "श्रेणियाँ",
    ),
    "My Books": (
        "আমার বই",
        "मेरी पुस्तकें",
    ),
    "Settings": (
        "সেটিংস",
        "सेटिंग्स",
    ),
    "Reports": (
        "প্রতিবেদন",
        "रिपोर्ट",
    ),
    "Discard Requests": (
        "বই বাতিলের আবেদন",
        "पुस्तक निरस्तीकरण अनुरोध",
    ),
}


def update_catalog(language, translation_index):

    po_path = TRANSLATION_DIR / language / "LC_MESSAGES" / "messages.po"

    if not po_path.is_file():
        raise FileNotFoundError(po_path)

    # Read the existing translation catalog.
    with po_path.open("rb") as po_file:
        catalog = read_po(po_file, locale=language)

    updated = 0
    preserved = 0

    for message in catalog:

        # Skip the catalog header.
        if not message.id:
            continue

        # Preserve all existing translations.
        if message.string:
            preserved += 1
            continue

        # Only update known singular messages.
        if isinstance(message.id, str) and message.id in TRANSLATIONS:
            message.string = TRANSLATIONS[message.id][translation_index]

            message.flags.discard("fuzzy")

            updated += 1

    # Check for remaining untranslated messages.
    missing = [message.id for message in catalog if message.id and not message.string]

    # Check for fuzzy translations.
    fuzzy = [message.id for message in catalog if message.id and message.fuzzy]

    # Validate the translation catalog.
    errors = list(catalog.check())

    print(f"\nLanguage: {language}")
    print("-" * 40)
    print(f"Updated translations: {updated}")
    print(f"Preserved translations: {preserved}")
    print(f"Missing translations: {len(missing)}")
    print(f"Fuzzy translations: {len(fuzzy)}")
    print(f"Validation errors: {len(errors)}")

    if missing:
        print("\nMissing messages:")
        print(*missing, sep="\n")

    if fuzzy:
        print("\nFuzzy messages:")
        print(*fuzzy, sep="\n")

    if errors:
        for message, message_errors in errors:
            print(message.id, message_errors)

        raise ValueError(f"Catalog validation failed: {language}")

    # Avoid rewriting an unchanged catalog.
    if updated == 0:
        print("No changes required.")
        return

    # Serialize before modifying the existing file.
    buffer = BytesIO()
    write_po(buffer, catalog)

    # Write to a temporary file first.
    temp_path = po_path.with_suffix(".po.tmp")
    temp_path.write_bytes(buffer.getvalue())

    # Replace the original only after successful serialization.
    temp_path.replace(po_path)

    print("Catalog updated successfully.")


def main():

    update_catalog("bn", 0)
    update_catalog("hi", 1)

    print("\nTranslation update completed.")


if __name__ == "__main__":
    main()
