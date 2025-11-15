/**
 * Artillery processor to capture response body sizes
 * This enables I/O metrics similar to JMeter
 */

module.exports = {
  /**
   * Called after each response to capture metrics
   */
  afterResponse: function(requestParams, response, context, ee, next) {
    // Get response body size
    const bodySize = response.body ? Buffer.byteLength(response.body, 'utf8') : 0;
    const statusCode = response.statusCode;
    
    // Emit custom metrics
    ee.emit('customStat', {
      stat: 'response_body_bytes',
      value: bodySize
    });
    
    // Track per-status-code metrics
    ee.emit('customStat', {
      stat: `status_${statusCode}_bytes`,
      value: bodySize
    });
    
    return next();
  }
};
