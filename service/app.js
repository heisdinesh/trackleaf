const express = require("express");
const cors = require("cors");
const helmet = require("helmet");
const cookieParser = require("cookie-parser");

const envConfig = require("./config/envConfig");
const requestId = require("./middleware/requestId");
const notFound = require("./middleware/notFound");
const CustomError = require("./utils/customError");

const app = express();

app.use(helmet());
app.use(requestId);
app.use(express.json({ limit: envConfig.REQUEST_BODY_LIMIT }));
app.use(
	express.urlencoded({ extended: true, limit: envConfig.REQUEST_BODY_LIMIT })
);
app.use(cors({ origin: envConfig.ALLOWED_ORIGINS, credentials: true }));
app.use(cookieParser());

// define routes
const healthRoute = require("./routes/health");

app.use("/", healthRoute);
// app.use("/api/v1/<resource>", require("./routes/<resource>Routes"));

app.use(notFound);
app.use(CustomError.handleError);

module.exports = app;
