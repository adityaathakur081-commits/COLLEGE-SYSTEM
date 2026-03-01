# from flask import Flask, request, jsonify, render_template
# from flask_cors import CORS
# from langchain_ollama import OllamaEmbeddings, OllamaLLM
# from langchain.chains import RetrievalQA
# from langchain.text_splitter import RecursiveCharacterTextSplitter
# from langchain.docstore.document import Document
# from langchain_community.vectorstores import FAISS
# from langchain_community.document_loaders import UnstructuredFileLoader
# import os
# import fitz
# import pytesseract
# from PIL import Image
# import json
# import re

# app = Flask(__name__)
# CORS(app)

# # --------------------- Directories ---------------------
# DATA_FOLDER = 'data'
# NEW_UPLOAD_FOLDER = 'new_uploads'
# FAISS_INDEX_PATH = 'faiss_index'
# METADATA_FILE = os.path.join(FAISS_INDEX_PATH, 'metadata.json')

# # Ensure directories exist
# os.makedirs(DATA_FOLDER, exist_ok=True)
# os.makedirs(NEW_UPLOAD_FOLDER, exist_ok=True)
# os.makedirs(FAISS_INDEX_PATH, exist_ok=True)

# # --------------------- LLM & Embeddings ---------------------
# llm = OllamaLLM(model="llama3.1")
# embeddings = OllamaEmbeddings(model="nomic-embed-text")
# qa_chain = None
# vectorstore = None

# # --------------------- Helpers ---------------------
# def extract_text_with_ocr(file_path):
#     """Extract text from PDF using OCR."""
#     full_text = ""
#     try:
#         with fitz.open(file_path) as doc:
#             for i, page in enumerate(doc):
#                 pix = page.get_pixmap(dpi=300)
#                 img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
#                 page_text = pytesseract.image_to_string(img)
#                 if page_text.strip():
#                     full_text += f"--- PAGE {i + 1} ---\n\n{page_text}\n\n"
#         return [Document(page_content=full_text, metadata={"source": file_path})]
#     except Exception as e:
#         print(f"OCR error for {file_path}: {e}")
#         return None

# def process_file(file_path):
#     """Load a file as Document objects (PDF or text)."""
#     ext = os.path.splitext(file_path)[1].lower()
#     if ext == '.pdf':
#         return extract_text_with_ocr(file_path)
#     else:
#         try:
#             return UnstructuredFileLoader(file_path).load()
#         except Exception as e:
#             print(f"Error loading {file_path}: {e}")
#             return None

# def load_metadata():
#     if os.path.exists(METADATA_FILE):
#         with open(METADATA_FILE, 'r') as f:
#             return json.load(f)
#     return {}

# def save_metadata(metadata):
#     with open(METADATA_FILE, 'w') as f:
#         json.dump(metadata, f)

# # --------------------- RAG Pipeline ---------------------
# def initialize_rag_pipeline():
#     """Load or create FAISS index from data + new_uploads."""
#     global qa_chain, vectorstore
#     metadata = load_metadata()
#     existing_files = metadata.get("files", {})

#     # Gather all files
#     all_files = []
#     for folder in [DATA_FOLDER, NEW_UPLOAD_FOLDER]:
#         for f in os.listdir(folder):
#             all_files.append(os.path.join(folder, f))

#     # Load FAISS index if exists
#     if os.path.exists(FAISS_INDEX_PATH) and existing_files:
#         try:
#             vectorstore = FAISS.load_local(FAISS_INDEX_PATH, embeddings, allow_dangerous_deserialization=True)
#             print("✅ Loaded existing FAISS index.")
#         except:
#             vectorstore = None

#     # Process new or updated files
#     for file_path in all_files:
#         if not os.path.isfile(file_path):
#             continue
#         filename = os.path.basename(file_path)
#         last_modified = os.path.getmtime(file_path)
#         file_record = existing_files.get(filename)

#         if not file_record or file_record["last_modified"] != last_modified:
#             print(f"📄 Processing new/updated file: {filename}")
#             docs = process_file(file_path)
#             if docs:
#                 splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
#                 chunks = splitter.split_documents(docs)
#                 if vectorstore:
#                     vectorstore.add_documents(chunks)
#                 else:
#                     vectorstore = FAISS.from_documents(chunks, embeddings)
#                 existing_files[filename] = {"last_modified": last_modified}

#     # Save FAISS and update RAG
#     if vectorstore:
#         vectorstore.save_local(FAISS_INDEX_PATH)
#         metadata["files"] = existing_files
#         save_metadata(metadata)
#         qa_chain = RetrievalQA.from_chain_type(
#             llm=llm,
#             retriever=vectorstore.as_retriever(),
#             return_source_documents=True
#         )
#         print("✅ RAG pipeline initialized.")
#     else:
#         print("⚠️ No documents found for RAG pipeline.")

# # --------------------- Routes ---------------------
# @app.route("/")
# def home():
#     return render_template("chat.html")

# @app.route("/upload", methods=["POST"])
# def upload_file():
#     """Upload file to NEW_UPLOAD_FOLDER and update RAG index."""
#     global qa_chain, vectorstore
#     if 'file' not in request.files:
#         return jsonify({"message": "No file provided"}), 400

#     file = request.files['file']
#     if file.filename == '':
#         return jsonify({"message": "No selected file"}), 400

#     # Save the file to the NEW_UPLOAD_FOLDER
#     file_path = os.path.join(NEW_UPLOAD_FOLDER, file.filename)
#     file.save(file_path)
#     last_modified = os.path.getmtime(file_path)

#     # Process the saved file
#     docs = process_file(file_path)
#     if not docs or not docs[0].page_content.strip():
#         # Handle cases where no text is extracted
#         os.remove(file_path) # Clean up the uploaded file
#         return jsonify({"message": f"Failed to extract text from '{file.filename}'"}), 400

#     splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
#     chunks = splitter.split_documents(docs)

#     # Add the new chunks to the vectorstore
#     if vectorstore:
#         vectorstore.add_documents(chunks)
#     else:
#         vectorstore = FAISS.from_documents(chunks, embeddings)

#     # Save the updated vectorstore and metadata
#     vectorstore.save_local(FAISS_INDEX_PATH)
#     metadata = load_metadata()
#     metadata.setdefault("files", {})[file.filename] = {"last_modified": last_modified}
#     save_metadata(metadata)

#     # Reinitialize RAG chain to use the updated retriever
#     qa_chain = RetrievalQA.from_chain_type(
#         llm=llm,
#         retriever=vectorstore.as_retriever(),
#         return_source_documents=True
#     )
#     return jsonify({"message": f"File '{file.filename}' uploaded successfully and indexed."}), 200

# @app.route("/search", methods=["POST"])
# def search():
#     data = request.get_json()
#     query = data.get("query", "").strip()
#     if not query:
#         return jsonify({"answer": "Please enter a question."})

#     if qa_chain:
#         try:
#             result = qa_chain.invoke({'query': query})
#             answer = result['result']
#             if not answer.strip() or answer.lower().startswith("i don't know"):
#                 answer = llm.invoke(query)

#             # Build source info
#             source_info = ""
#             for doc in result.get('source_documents', []):
#                 file_name = os.path.basename(doc.metadata.get('source', 'Unknown'))
#                 page_match = re.search(r'--- PAGE (\d+) ---', doc.page_content)
#                 page = f"Page {page_match.group(1)}" if page_match else ""
#                 source_info += f"{file_name} {page} "

#             return jsonify({"answer": answer, "source": source_info.strip()})
#         except Exception as e:
#             return jsonify({"answer": f"Error: {str(e)}"}), 500
#     else:
#         return jsonify({"answer": llm.invoke(query), "source": ""})

# if __name__ == "__main__":
#     initialize_rag_pipeline()
#     app.run(debug=True)




from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from langchain_ollama import OllamaEmbeddings, OllamaLLM
from langchain.chains import RetrievalQA
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.docstore.document import Document
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import UnstructuredFileLoader
import os
import fitz
import pytesseract
from PIL import Image
import json
import re

app = Flask(__name__)
CORS(app)

# --------------------- Directories ---------------------
DATA_FOLDER = 'data'
NEW_UPLOAD_FOLDER = 'new_uploads'
FAISS_INDEX_PATH = 'faiss_index'
METADATA_FILE = os.path.join(FAISS_INDEX_PATH, 'metadata.json')

# Ensure directories exist
os.makedirs(DATA_FOLDER, exist_ok=True)
os.makedirs(NEW_UPLOAD_FOLDER, exist_ok=True)
os.makedirs(FAISS_INDEX_PATH, exist_ok=True)

# --------------------- LLM & Embeddings ---------------------
llm = OllamaLLM(model="llama3.1")
embeddings = OllamaEmbeddings(model="nomic-embed-text")
qa_chain = None
vectorstore = None

# --------------------- Helpers ---------------------
def extract_text_with_ocr(file_path):
    """Extract text from PDF using OCR."""
    full_text = ""
    try:
        with fitz.open(file_path) as doc:
            for i, page in enumerate(doc):
                pix = page.get_pixmap(dpi=300)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                page_text = pytesseract.image_to_string(img)
                if page_text.strip():
                    full_text += f"--- PAGE {i + 1} ---\n\n{page_text}\n\n"
        return [Document(page_content=full_text, metadata={"source": file_path})]
    except Exception as e:
        print(f"OCR error for {file_path}: {e}")
        return None

def process_file(file_path):
    """Load a file as Document objects (PDF or text)."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.pdf':
        return extract_text_with_ocr(file_path)
    else:
        try:
            return UnstructuredFileLoader(file_path).load()
        except Exception as e:
            print(f"Error loading {file_path}: {e}")
            return None

def load_metadata():
    if os.path.exists(METADATA_FILE):
        with open(METADATA_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_metadata(metadata):
    with open(METADATA_FILE, 'w') as f:
        json.dump(metadata, f)

# --------------------- RAG Pipeline ---------------------
def initialize_rag_pipeline():
    """Load or create FAISS index from data + new_uploads."""
    global qa_chain, vectorstore
    metadata = load_metadata()
    existing_files = metadata.get("files", {})

    # Gather all files
    all_files = []
    for folder in [DATA_FOLDER, NEW_UPLOAD_FOLDER]:
        for f in os.listdir(folder):
            all_files.append(os.path.join(folder, f))

    # Load FAISS index if exists
    if os.path.exists(FAISS_INDEX_PATH) and existing_files:
        try:
            vectorstore = FAISS.load_local(FAISS_INDEX_PATH, embeddings, allow_dangerous_deserialization=True)
            print("✅ Loaded existing FAISS index.")
        except:
            vectorstore = None

    # Process new or updated files
    for file_path in all_files:
        if not os.path.isfile(file_path):
            continue
        filename = os.path.basename(file_path)
        last_modified = os.path.getmtime(file_path)
        file_record = existing_files.get(filename)

        if not file_record or file_record["last_modified"] != last_modified:
            print(f"📄 Processing new/updated file: {filename}")
            docs = process_file(file_path)
            if docs:
                splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
                chunks = splitter.split_documents(docs)
                if vectorstore:
                    vectorstore.add_documents(chunks)
                else:
                    vectorstore = FAISS.from_documents(chunks, embeddings)
                existing_files[filename] = {"last_modified": last_modified}

    # Save FAISS and update RAG
    if vectorstore:
        vectorstore.save_local(FAISS_INDEX_PATH)
        metadata["files"] = existing_files
        save_metadata(metadata)
        qa_chain = RetrievalQA.from_chain_type(
            llm=llm,
            retriever=vectorstore.as_retriever(),
            return_source_documents=True
        )
        print("✅ RAG pipeline initialized.")
    else:
        print("⚠️ No documents found for RAG pipeline.")

# --------------------- Routes ---------------------
@app.route("/")
def home():
    return render_template("chat.html")

@app.route("/upload", methods=["POST"])
def upload_file():
    """Upload file to NEW_UPLOAD_FOLDER and update RAG index."""
    global qa_chain, vectorstore
    if 'file' not in request.files:
        return jsonify({"message": "No file provided"}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({"message": "No selected file"}), 400

    # Save the file to the NEW_UPLOAD_FOLDER
    file_path = os.path.join(NEW_UPLOAD_FOLDER, file.filename)
    file.save(file_path)
    last_modified = os.path.getmtime(file_path)

    # Process the saved file
    docs = process_file(file_path)
    if not docs or not docs[0].page_content.strip():
        # Handle cases where no text is extracted
        os.remove(file_path) # Clean up the uploaded file
        return jsonify({"message": f"Failed to extract text from '{file.filename}'"}), 400

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(docs)

    # Add the new chunks to the vectorstore
    if vectorstore:
        vectorstore.add_documents(chunks)
    else:
        vectorstore = FAISS.from_documents(chunks, embeddings)

    # Save the updated vectorstore and metadata
    vectorstore.save_local(FAISS_INDEX_PATH)
    metadata = load_metadata()
    metadata.setdefault("files", {})[file.filename] = {"last_modified": last_modified}
    save_metadata(metadata)

    # Reinitialize RAG chain to use the updated retriever
    qa_chain = RetrievalQA.from_chain_type(
        llm=llm,
        retriever=vectorstore.as_retriever(),
        return_source_documents=True
    )
    return jsonify({"message": f"File '{file.filename}' uploaded successfully and indexed."}), 200

@app.route("/search", methods=["POST"])
def search():
    data = request.get_json()
    query = data.get("query", "").strip()
    if not query:
        return jsonify({"answer": "Please enter a question."})

    if qa_chain:
        try:
            result = qa_chain.invoke({'query': query})
            answer = result['result']
            if not answer.strip() or answer.lower().startswith("i don't know"):
                answer = llm.invoke(query)

            # Build source info
            source_info = ""
            for doc in result.get('source_documents', []):
                file_name = os.path.basename(doc.metadata.get('source', 'Unknown'))
                page_match = re.search(r'--- PAGE (\d+) ---', doc.page_content)
                page = f"Page {page_match.group(1)}" if page_match else ""
                source_info += f"{file_name} {page} "

            return jsonify({"answer": answer, "source": source_info.strip()})
        except Exception as e:
            return jsonify({"answer": f"Error: {str(e)}"}), 500
    else:
        return jsonify({"answer": llm.invoke(query), "source": ""})

if __name__ == "__main__":
    initialize_rag_pipeline()
    app.run(debug=True)