const CustomError = require("../utils/customError");
const commonErrorCodes = require("../utils/errorCodes/common");

const notFound = (req, res, next) => {
	next(new CustomError(commonErrorCodes.NOT_FOUND));
};

module.exports = notFound;
