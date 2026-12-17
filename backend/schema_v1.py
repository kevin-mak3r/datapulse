import sqlalchemy as s

meta = s.MetaData()


def table(name, *fields, tenant=True):
    return s.Table(
        name,
        meta,
        s.Column("id", s.Integer, primary_key=True),
        *([fk("org", "organizations")] if tenant else []),
        *fields,
    )


def col(name, t=s.String(160), **kw):
    return s.Column(name, t, nullable=False, **kw)


def fk(name, target):
    return s.Column(name, s.Integer, s.ForeignKey(target + ".id"), nullable=False, index=True)


def stamp():
    return col("created", s.DateTime(timezone=True), server_default=s.func.now())


def data():
    return col("data", s.JSON)


def unique(*keys):
    return s.UniqueConstraint("org", *keys)


orgs = table("organizations", col("name"), tenant=False)
users = table("users", col("email", unique=True), col("password"), tenant=False)
members = table(
    "organization_members",
    fk("uid", "users"),
    col("role"),
    unique("uid"),
    s.CheckConstraint("role in ('admin','editor','lector')"),
)
sessions = table(
    "sessions",
    fk("uid", "users"),
    col("token", unique=True),
    col("expires", s.DateTime(timezone=True)),
)
catalog = {}
for key in ["branches", "categories", "customers", "salespersons", "products"]:
    catalog[key] = table(
        "product_categories" if key == "categories" else key,
        col("name"),
        *([fk("category", "product_categories")] if key == "products" else []),
        unique("name"),
    )
sales = table(
    "sales",
    col("ref"),
    col("day", s.Date),
    fk("branch", "branches"),
    fk("seller", "salespersons"),
    fk("customer", "customers"),
    unique("ref"),
    s.Index("sales_period", "org", "day"),
)
items = table(
    "sale_items",
    fk("sale", "sales"),
    fk("product", "products"),
    col("units", s.Integer),
    col("price", s.Numeric(16, 2)),
    s.CheckConstraint("units>0 and price>0"),
)
jobs = table(
    "import_jobs",
    col("name"),
    col("status"),
    col("progress", s.Integer, default=0),
    col("valid", s.Integer, default=0),
    data(),
    stamp(),
    col("message", default=""),
    s.Column("dispatch_after", s.DateTime(timezone=True)),
)
files = table(
    "import_files",
    fk("job", "import_jobs"),
    col("content", s.LargeBinary),
    unique("job"),
)
errors = table(
    "import_errors",
    fk("job", "import_jobs"),
    col("line", s.Integer),
    col("reason"),
    unique("job", "line"),
)
stage = table(
    "staging",
    fk("job", "import_jobs"),
    col("line", s.Integer),
    col("ref"),
    data(),
    unique("job", "ref"),
)
rules = table("data_quality_rules", col("name"), col("limit_value", s.Integer), unique("name"))
reports = table("saved_reports", col("name"), data(), stamp())
runs = table(
    "report_executions",
    fk("report", "saved_reports"),
    col("status"),
    s.Column("content", s.LargeBinary),
    s.Column("dispatch_after", s.DateTime(timezone=True)),
    stamp(),
)
forecasts = table("forecast_runs", data(), stamp())
audit = table("audit_logs", fk("uid", "users"), col("action"), stamp())
