from datetime import date
from typing import Annotated
from fastapi import Path, Query

MAX_INT = 2_147_483_647
Id = Annotated[int, Path(ge=1, le=MAX_INT)]
FilterDate = Annotated[date | None, Query(ge=date(2000, 1, 1), le=date(2100, 12, 31))]