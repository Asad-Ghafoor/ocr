import pandas as pd
import pdfplumber
from docx import Document
from langchain_openai import OpenAI
from langchain.agents import Tool
from app.core.envconfig import settings
import json
import io
from datetime import datetime
from io import BytesIO


def _get_llm():
    try:
        if settings.OPENAI_API_KEY:
            print("Using OpenAI...")
            return OpenAI(temperature=0, openai_api_key=settings.OPENAI_API_KEY)
        else:
            raise ValueError("No valid OpenAI configuration found.")
    except Exception as e:
        print(f"Error initializing LLM: {e}")
        raise


llm = _get_llm()


def extract_excel(filename: str, columns: list, contents: str, file_size_mb, query):
    try:
        df = pd.read_excel(io.BytesIO(contents))
        if query:
            column_data = df.columns.tolist()
            prompt = f"""
Analyze the available columns in this Excel file: {column_data}. 
Identify and extract ONLY the column names that are relevant to the query: "{query}".
Return the results as a JSON-formatted list of strings containing the matching column names.
Example output format: ["column_name1", "column_name2", "column_name3"]
Important: Only return column names that directly match or are clearly related to the query.
            """
            response = llm.invoke(prompt)
            column_data = json.loads(response)
            print(column_data)
            columns = column_data

        if columns:
            available_columns = [col for col in columns if col in df.columns]
            if available_columns:
                df = df[available_columns]

        result = {
            "fileName": filename,
            "fileSize": file_size_mb,
            "table_data": df.to_dict(orient="records"),
            "file_type": "xlsx",
            "status": "processed",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }
        return result
    except Exception as e:
        return {
            "fileName": filename,
            "fileSize": file_size_mb,
            "table_data": [],
            "file_type": "excel",
            "status": "error",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }


def extract_docx(
    filename: str, columns: list, contents: bytes, file_size_mb: float, query
):
    print(query)
    try:
        doc_file = BytesIO(contents)
        doc = Document(doc_file)

        result = {
            "fileName": filename,
            "fileSize": file_size_mb,
            "table_data": [],
            "file_type": "docx",
            "status": "processed",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }

        for table_num, tbl in enumerate(doc.tables, start=1):
            data = [[c.text for c in r.cells] for r in tbl.rows]
            print(data)
            if len(data) > 1:
                if query:
                    prompt = f"""
Please analyze the following table data from table {table_num} 
and extract ONLY the data related to: {query}

Table Data:
{json.dumps(data, indent=2)}

Requirements:
1. Identify the column containing data related to: {query}
2. Extract that column's data along with its header
3. Format as a JSON array of objects where each object contains:
   - The header name as a key
   - The corresponding value from the response column as the value
4. If no matching data is found, return an empty array
5. Example format:
   [{{"header_name": "value1"}}, {{"header_name": "value2"}}]

Return ONLY the JSON array, nothing else.
                    """
                else:
                    prompt = f"""
Please analyze the following table data from table {table_num} 
and extract information matching these columns: {', '.join(columns)}.

Table Data:
{json.dumps(data, indent=2)}

Requirements:
1. Return only the data that matches the specified columns: {', '.join(columns)}
2. Format as a JSON array of objects where each object represents a row
3. Each object should use the column names as keys and corresponding values
4. Example format:
   [{{"Column1": "value1", "Column2": "value2"}}]
5. Make reasonable inferences when data can be logically connected
6. Skip any rows that don't contain any of the specified columns
7. If the table is empty, return an empty JSON array
8. If a column is not present in the table, ignore that column

Return ONLY the JSON array, nothing else.
                    """

                response = llm.invoke(prompt)

                try:
                    json_data = json.loads(response)
                    if not isinstance(json_data, list):
                        json_data = []
                except json.JSONDecodeError:
                    json_data = []

                result["table_data"].append(
                    {
                        "table_no": table_num,
                        "json_data": json_data,
                    }
                )

        now = datetime.now().isoformat()
        result["created_at"] = now
        result["updated_at"] = now

        return result

    except Exception as e:
        print(f"Error processing DOCX: {e}")
        return {
            "fileName": filename,
            "fileSize": file_size_mb,
            "table_data": [],
            "file_type": "docx",
            "status": "error",
            "error": str(e),
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }


def extract_pdf(filename: str, columns: list, contents: str, file_size_mb, query):
    try:
        with pdfplumber.open(io.BytesIO(contents)) as pdf:
            result = {
                "fileName": filename,
                "fileSize": file_size_mb,
                "table_data": [],
                "file_type": "pdf",
                "status": "processed",
            }

            for page_num, page in enumerate(pdf.pages, start=1):
                tables = page.extract_tables()
                for table_num, table in enumerate(tables, start=1):
                    if len(table) > 1:
                        if query:
                            prompt = f"""
Please analyze the following table data from page {page_num}, table {table_num} 
and extract ONLY the data related to: {query}

Table Data:
{json.dumps(table, indent=2)}

Requirements:
1. Identify the column containing data related to: {query}
2. Extract that column's data only (don't include other columns)
3. Format as a JSON array of objects where each object contains:
   - The header name as a key
   - The corresponding value from the matching column as value
4. If no matching data is found, return an empty array
5. Example format:
   [{{"header_name": "value1"}}, {{"header_name": "value2"}}]

Return ONLY the JSON array, nothing else.
                            """
                        else:
                            prompt = f"""
Please analyze the following table data from page {page_num}, table {table_num} 
and extract information matching these columns: {', '.join(columns)}.

Table Data:
{json.dumps(table, indent=2)}

Requirements:
1. Return only the data that matches the specified columns: {', '.join(columns)}
2. Format as a JSON array of objects where each object represents a row
3. Each object should contain only the specified columns
4. Make reasonable inferences when data can be logically connected
5. Skip any rows that don't contain any of the specified columns
6. If the table is empty, return an empty JSON array
7. If a column is not present in the table, ignore that column

Return ONLY the JSON array, nothing else.
                            """

                        response = llm.invoke(prompt)

                        try:
                            json_data = json.loads(response)
                            if not isinstance(json_data, list):
                                json_data = []
                        except json.JSONDecodeError:
                            json_data = []

                        result["table_data"].append(
                            {
                                "page_no": page_num,
                                "table_no": table_num,
                                "json_data": json_data,
                            }
                        )

            now = datetime.now().isoformat()
            result["created_at"] = now
            result["updated_at"] = now

            return result

    except Exception as e:
        print(f"Error processing PDF: {e}")
        return {
            "fileName": filename,
            "fileSize": file_size_mb,
            "table_data": [],
            "file_type": "pdf",
            "status": "error",
            "error": str(e),
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }


tools = [
    Tool(
        name="ExcelExtractor",
        func=lambda filename, cols, contents, file_size_mb, query: extract_excel(
            filename, cols, contents, file_size_mb, query
        ),
        description="Extract columns from Excel",
    ),
    Tool(
        name="WordExtractor",
        func=lambda filename, cols, contents, file_size_mb, query: extract_docx(
            filename, cols, contents, file_size_mb, query
        ),
        description="Extract columns from DOCX",
    ),
    Tool(
        name="PDFExtractor",
        func=lambda filename, cols, contents, file_size_mb, query: extract_pdf(
            filename, cols, contents, file_size_mb, query
        ),
        description="Extract columns from PDF",
    ),
]


def get_extractor_tool(filename, columns, contents, file_size_mb, query):
    if filename.endswith((".xlsx", ".xls")):
        return extract_excel(filename, columns, contents, file_size_mb, query)
    elif filename.endswith((".docx", ".doc")):
        return extract_docx(filename, columns, contents, file_size_mb, query)
    elif filename.endswith(".pdf"):
        return extract_pdf(filename, columns, contents, file_size_mb, query)
    else:
        raise ValueError("Unsupported file type")
