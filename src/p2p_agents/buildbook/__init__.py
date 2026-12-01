"""Process Director AP build book: read it, derive a new entity's configuration, deploy it through
transports, verify it, and write the filled book back — without manual typing.

The build book is the Excel workbook with a "Build Details" index (one row per customizing object,
work package, status, transport) and one sheet per object (T101..T224: the SAP table entries;
M101..M106: background jobs).
"""

from p2p_agents.buildbook.book import Book, BookObject, ObjectTable, load_book, write_book

__all__ = ["Book", "BookObject", "ObjectTable", "load_book", "write_book"]
