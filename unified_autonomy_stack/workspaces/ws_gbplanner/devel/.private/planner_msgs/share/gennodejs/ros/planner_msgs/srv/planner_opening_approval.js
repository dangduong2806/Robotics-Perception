// Auto-generated. Do not edit!

// (in-package planner_msgs.srv)


"use strict";

const _serializer = _ros_msg_utils.Serialize;
const _arraySerializer = _serializer.Array;
const _deserializer = _ros_msg_utils.Deserialize;
const _arrayDeserializer = _deserializer.Array;
const _finder = _ros_msg_utils.Find;
const _getByteLength = _ros_msg_utils.getByteLength;

//-----------------------------------------------------------


//-----------------------------------------------------------

class planner_opening_approvalRequest {
  constructor(initObj={}) {
    if (initObj === null) {
      // initObj === null is a special case for deserialization where we don't initialize fields
      this.approval = null;
    }
    else {
      if (initObj.hasOwnProperty('approval')) {
        this.approval = initObj.approval
      }
      else {
        this.approval = 0;
      }
    }
  }

  static serialize(obj, buffer, bufferOffset) {
    // Serializes a message object of type planner_opening_approvalRequest
    // Serialize message field [approval]
    bufferOffset = _serializer.int32(obj.approval, buffer, bufferOffset);
    return bufferOffset;
  }

  static deserialize(buffer, bufferOffset=[0]) {
    //deserializes a message object of type planner_opening_approvalRequest
    let len;
    let data = new planner_opening_approvalRequest(null);
    // Deserialize message field [approval]
    data.approval = _deserializer.int32(buffer, bufferOffset);
    return data;
  }

  static getMessageSize(object) {
    return 4;
  }

  static datatype() {
    // Returns string type for a service object
    return 'planner_msgs/planner_opening_approvalRequest';
  }

  static md5sum() {
    //Returns md5sum for a message object
    return 'fdde2b9024262d710e41f622be38a6ac';
  }

  static messageDefinition() {
    // Returns full string definition for message
    return `
    int32 kApproved = 0
    int32 kRejected = 1
    int32 kReEvaluate = 2
    
    int32 approval
    
    
    `;
  }

  static Resolve(msg) {
    // deep-construct a valid message object instance of whatever was passed in
    if (typeof msg !== 'object' || msg === null) {
      msg = {};
    }
    const resolved = new planner_opening_approvalRequest(null);
    if (msg.approval !== undefined) {
      resolved.approval = msg.approval;
    }
    else {
      resolved.approval = 0
    }

    return resolved;
    }
};

// Constants for message
planner_opening_approvalRequest.Constants = {
  KAPPROVED: 0,
  KREJECTED: 1,
  KREEVALUATE: 2,
}

class planner_opening_approvalResponse {
  constructor(initObj={}) {
    if (initObj === null) {
      // initObj === null is a special case for deserialization where we don't initialize fields
    }
    else {
    }
  }

  static serialize(obj, buffer, bufferOffset) {
    // Serializes a message object of type planner_opening_approvalResponse
    return bufferOffset;
  }

  static deserialize(buffer, bufferOffset=[0]) {
    //deserializes a message object of type planner_opening_approvalResponse
    let len;
    let data = new planner_opening_approvalResponse(null);
    return data;
  }

  static getMessageSize(object) {
    return 0;
  }

  static datatype() {
    // Returns string type for a service object
    return 'planner_msgs/planner_opening_approvalResponse';
  }

  static md5sum() {
    //Returns md5sum for a message object
    return 'd41d8cd98f00b204e9800998ecf8427e';
  }

  static messageDefinition() {
    // Returns full string definition for message
    return `
    
    `;
  }

  static Resolve(msg) {
    // deep-construct a valid message object instance of whatever was passed in
    if (typeof msg !== 'object' || msg === null) {
      msg = {};
    }
    const resolved = new planner_opening_approvalResponse(null);
    return resolved;
    }
};

module.exports = {
  Request: planner_opening_approvalRequest,
  Response: planner_opening_approvalResponse,
  md5sum() { return 'fdde2b9024262d710e41f622be38a6ac'; },
  datatype() { return 'planner_msgs/planner_opening_approval'; }
};
