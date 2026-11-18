const express = require("express");
const router = express.Router();
const {
	getHealthStatus,
	getDbHealthStatus,
} = require("../controllers/healthController");

router.route("/health").get(getHealthStatus);
router.route("/health/db").get(getDbHealthStatus);

module.exports = router;
