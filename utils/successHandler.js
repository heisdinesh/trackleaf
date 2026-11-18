const successHandler = (res, data, message = "Success", statusCode = 200) => {
	res.status(statusCode).json({
		data,
		success: true,
		message,
		error: null,
	});
};

module.exports = successHandler;
