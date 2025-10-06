from app.core.envconfig import settings
from llama_parse import LlamaParse
from llama_index.core import SimpleDirectoryReader
from typing import Dict, Any, List
import pandas as pd
from tabulate import tabulate
import camelot
import io
import json
import re
import os


async def extract_llamaparse(file_path: str) -> Dict[str, Any]:
    """Extract markdown tables from a PDF with page number using LlamaParse."""
    standard_parser = LlamaParse(
        api_key=settings.LLAMAPARSE_API_KEY, result_type="markdown", premium_mode=False
    )

    try:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF file not found at path: {file_path}")

        documents = SimpleDirectoryReader(
            input_files=[file_path], file_extractor={".pdf": standard_parser}
        ).load_data()

        table_pattern = (
            r"((\|.+\|[\r\n]+)+(\|[-:]+[-|:\s]*\|[\r\n]+)+((\|.*\|[\r\n]+)*))"
        )
        # table_pattern = r"((?:\|.*\|\s*\n){2,})"
        extracted_tables: List[Dict[str, Any]] = []
        for i, doc in enumerate(documents):
            print("doc", doc.text)
            page_number = doc.metadata.get("page_label", i + 1)
            matches = re.findall(table_pattern, doc.text)
            print("matches", matches)
            for match in matches:
                print("in seconf loop ---------------------")
                # print("match", match)
                table_md = match[0].strip()
                extracted_tables.append({"page_number": page_number, "table": table_md})

        return {"tables": extracted_tables}

    except Exception as e:
        return {"error": str(e)}


async def extract_pdf_tables(file_path: str) -> List[Dict[str, Any]]:
    try:
        tables = camelot.read_pdf(file_path, pages="all")
        result = []
        page_table_count = {}

        for i, table in enumerate(tables):
            df = table.df
            page_number = table.page

            if page_number not in page_table_count:
                page_table_count[page_number] = 1
            else:
                page_table_count[page_number] += 1

            table_number = page_table_count[page_number]

            if df.shape[0] > 1:
                header = df.iloc[0].tolist()

                header = [h.strip().replace(" ", "_") for h in header]
                rows = df.iloc[1:]
                table_data = [dict(zip(header, row)) for _, row in rows.iterrows()]
            else:
                table_data = df.to_dict(orient="records")
            result.append(
                {
                    "page_no": int(page_number),
                    "table_no": table_number,
                    "json_data": table_data,
                }
            )
        del tables
        return result
    

    except Exception as e:
        print(f"Error extracting tables: {e}")
        return []

async def pdf_parsedata_to_json(result):
    table_entries = result
    dataframes = []

    for i, entry in enumerate(table_entries):
        page_number = entry["page_number"]
        raw_table = entry["table"].strip()

        if not raw_table or "|" not in raw_table:
            continue

        lines = [
            line for line in raw_table.splitlines() if line.strip().startswith("|")
        ]
        markdown_clean = "\n".join(lines)

        try:
            df = pd.read_csv(io.StringIO(markdown_clean), sep="|", engine="python")
            df = df.dropna(axis=1, how="all")
            df.columns = [col.strip().replace(" ", "_") for col in df.columns]
            df = df.drop(index=0, errors="ignore")
            dataframes.append((df, page_number))
        except Exception as e:
            print(f"⚠️ Skipping malformed table from page {page_number}: {e}")

    json_output = []

    for i, (df, page_number) in enumerate(dataframes):
        table_info = {
            "page_no": page_number,
            "table_no": i + 1,
            "json_data": df.to_dict(orient="records"),
        }
        json_output.append(table_info)

    if json_output:
        return json_output


async def json_show_tables(file_name):
    with open(file_name, "r") as f:
        json_tables = json.load(f)
    dataframes_with_pages = []

    for entry in json_tables:
        df = pd.DataFrame(entry["json_data"])
        page_no = entry["page_no"]
        table_no = entry.get("table_no", None)
        dataframes_with_pages.append((df, page_no, table_no))
    for df, page_no, table_no in dataframes_with_pages:
        print(f"\n📄 Table {table_no} (from Page {page_no}):\n")
        print(tabulate(df, headers="keys", tablefmt="grid", showindex=False))
