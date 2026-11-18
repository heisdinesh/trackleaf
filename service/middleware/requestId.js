const { ulid } = require("ulid");

// Stamp every request with an ID for log correlation.
const requestId = (req, res, next) => {
	req.id = req.headers["x-request-id"] || `req-${ulid().toLowerCase()}`;
	res.setHeader("x-request-id", req.id);
	next();
};

module.exports = requestId;
