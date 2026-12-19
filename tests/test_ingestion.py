from app.knowledge.document_loader import load_document
from app.knowledge.text_cleaner import clean_blocks


def run_test():
    files = [
        "uploaded_documents/abc_technologies.txt",
        "uploaded_documents/xyz_academy.txt",
    ]

    for path in files:
        raw_blocks = load_document(path)
        cleaned = clean_blocks(raw_blocks)
        print("=" * 50)
        print(f"FILE: {path} | BLOCKS: {len(cleaned)}")
        for block in cleaned:
            print("METADATA:", block["metadata"])
            print("CONTENT:\n" + block["text"])


if __name__ == "__main__":
    run_test()