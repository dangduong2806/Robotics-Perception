// Auto-generated. Do not edit!

// (in-package planner_msgs.msg)


"use strict";

const _serializer = _ros_msg_utils.Serialize;
const _arraySerializer = _serializer.Array;
const _deserializer = _ros_msg_utils.Deserialize;
const _arrayDeserializer = _deserializer.Array;
const _finder = _ros_msg_utils.Find;
const _getByteLength = _ros_msg_utils.getByteLength;
let OpeningDetection = require('./OpeningDetection.js');

//-----------------------------------------------------------

class MultipleOpeningDetections {
  constructor(initObj={}) {
    if (initObj === null) {
      // initObj === null is a special case for deserialization where we don't initialize fields
      this.multiple_detections = null;
    }
    else {
      if (initObj.hasOwnProperty('multiple_detections')) {
        this.multiple_detections = initObj.multiple_detections
      }
      else {
        this.multiple_detections = [];
      }
    }
  }

  static serialize(obj, buffer, bufferOffset) {
    // Serializes a message object of type MultipleOpeningDetections
    // Serialize message field [multiple_detections]
    // Serialize the length for message field [multiple_detections]
    bufferOffset = _serializer.uint32(obj.multiple_detections.length, buffer, bufferOffset);
    obj.multiple_detections.forEach((val) => {
      bufferOffset = OpeningDetection.serialize(val, buffer, bufferOffset);
    });
    return bufferOffset;
  }

  static deserialize(buffer, bufferOffset=[0]) {
    //deserializes a message object of type MultipleOpeningDetections
    let len;
    let data = new MultipleOpeningDetections(null);
    // Deserialize message field [multiple_detections]
    // Deserialize array length for message field [multiple_detections]
    len = _deserializer.uint32(buffer, bufferOffset);
    data.multiple_detections = new Array(len);
    for (let i = 0; i < len; ++i) {
      data.multiple_detections[i] = OpeningDetection.deserialize(buffer, bufferOffset)
    }
    return data;
  }

  static getMessageSize(object) {
    let length = 0;
    length += 60 * object.multiple_detections.length;
    return length + 4;
  }

  static datatype() {
    // Returns string type for a message object
    return 'planner_msgs/MultipleOpeningDetections';
  }

  static md5sum() {
    //Returns md5sum for a message object
    return '704cedf574a7313379985d8294647fb4';
  }

  static messageDefinition() {
    // Returns full string definition for message
    return `
    planner_msgs/OpeningDetection[] multiple_detections
    ================================================================================
    MSG: planner_msgs/OpeningDetection
    int32 id
    geometry_msgs/Pose pose
    ================================================================================
    MSG: geometry_msgs/Pose
    # A representation of pose in free space, composed of position and orientation. 
    Point position
    Quaternion orientation
    
    ================================================================================
    MSG: geometry_msgs/Point
    # This contains the position of a point in free space
    float64 x
    float64 y
    float64 z
    
    ================================================================================
    MSG: geometry_msgs/Quaternion
    # This represents an orientation in free space in quaternion form.
    
    float64 x
    float64 y
    float64 z
    float64 w
    
    `;
  }

  static Resolve(msg) {
    // deep-construct a valid message object instance of whatever was passed in
    if (typeof msg !== 'object' || msg === null) {
      msg = {};
    }
    const resolved = new MultipleOpeningDetections(null);
    if (msg.multiple_detections !== undefined) {
      resolved.multiple_detections = new Array(msg.multiple_detections.length);
      for (let i = 0; i < resolved.multiple_detections.length; ++i) {
        resolved.multiple_detections[i] = OpeningDetection.Resolve(msg.multiple_detections[i]);
      }
    }
    else {
      resolved.multiple_detections = []
    }

    return resolved;
    }
};

module.exports = MultipleOpeningDetections;
