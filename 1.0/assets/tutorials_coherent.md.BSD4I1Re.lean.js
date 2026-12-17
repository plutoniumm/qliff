import{C as Kt,w as c1}from"./chunks/colors.BXQUxeIL.js";import{o as ur,p as Oe,I as w3,J as y3,E as M3,K as E3,t as jn,A as Gn,h as b3,a as Dn,b as Hn,c as Fn,w as di,s as ue,D as k3,d as Vt,z as Ae,g as ct,j as te,B as hn,u as xe,q as Di,v as S3,x as Wn,C as Tn,e as A3,f as pr,y as pa,n as C3}from"./chunks/theme.DSeKLDlf.js";import{L as L3}from"./chunks/LinePlot.BeP3ndaC.js";import{C as ma,o as et,c as nt,j as n,a as v,E as un,a8 as dt,k as Ui,w as hs}from"./chunks/framework.BHUshsjg.js";/**
 * @license
 * Copyright 2010-2026 Three.js Authors
 * SPDX-License-Identifier: MIT
 */const I2="187",R3=0,u1=1,D3=2,Ns=1,H3=2,Yi=3,Yn=0,Ge=1,An=2,Li=0,Ki=1,p1=2,m1=3,f1=4,F3=5,Ci=100,P3=101,I3=102,N3=103,V3=104,U3=200,B3=201,O3=202,z3=203,mr=204,fr=205,G3=206,Z3=207,W3=208,X3=209,q3=210,j3=211,Y3=212,J3=213,K3=214,qa=0,ja=1,Ya=2,$i=3,Ja=4,Ka=5,$a=6,t2=7,Tr=0,$3=1,to=2,Ln=0,Qr=1,gr=2,xr=3,_r=4,vr=5,wr=6,yr=7,Mr=300,Hi=301,ts=302,fa=303,Ta=304,e2=1e3,Cn=1001,n2=1002,Re=1003,eo=1004,cs=1005,ze=1006,Qa=1007,Xn=1008,qe=1009,Er=1010,br=1011,es=1012,N2=1013,vn=1014,Qn=1015,wn=1016,V2=1017,U2=1018,Fi=1020,kr=35902,Sr=35899,Ar=1021,Cr=1022,gn=1023,Jn=1026,qn=1027,Lr=1028,B2=1029,oi=1030,O2=1031,z2=1033,Vs=33776,Us=33777,Bs=33778,Os=33779,i2=35840,s2=35841,a2=35842,r2=35843,o2=36196,l2=37492,d2=37496,h2=37488,c2=37489,Ws=37490,u2=37491,p2=37808,m2=37809,f2=37810,T2=37811,Q2=37812,g2=37813,x2=37814,_2=37815,v2=37816,w2=37817,y2=37818,M2=37819,E2=37820,b2=37821,k2=36492,S2=36494,A2=36495,C2=36283,L2=36284,Xs=36285,R2=36286,no=3200,D2=0,io=1,Zn="",tn="srgb",qs="srgb-linear",js="linear",le="srgb",ga=7680,so=519,ao=512,ro=513,oo=514,Rr=515,lo=516,ho=517,Dr=518,Hr=519,Fr=35044,T1="300 es",ln=2e3,ns=2001;function co(s){for(let t=s.length-1;t>=0;--t)if(s[t]>=65535)return!0;return!1}function Ys(s){return document.createElementNS("http://www.w3.org/1999/xhtml",s)}function uo(){const s=Ys("canvas");return s.style.display="block",s}const Q1={};function Js(...s){const t="THREE."+s.shift();console.log(t,...s)}function Pr(s){const t=s[0];if(typeof t=="string"&&t.startsWith("TSL:")){const e=s[1];e&&e.isStackTrace?s[0]+=" "+e.getLocation():s[1]='Stack trace not available. Enable "THREE.Node.captureStackTrace" to capture stack traces.'}return s}function Ut(...s){s=Pr(s);const t="THREE."+s.shift();{const e=s[0];e&&e.isStackTrace?console.warn(e.getError(t)):console.warn(t,...s)}}function ae(...s){s=Pr(s);const t="THREE."+s.shift();{const e=s[0];e&&e.isStackTrace?console.error(e.getError(t)):console.error(t,...s)}}function zs(...s){const t=s.join(" ");t in Q1||(Q1[t]=!0,Ut(...s))}function po(s,t,e){return new Promise(function(i,a){function r(){switch(s.clientWaitSync(t,s.SYNC_FLUSH_COMMANDS_BIT,0)){case s.WAIT_FAILED:a();break;case s.TIMEOUT_EXPIRED:setTimeout(r,e);break;default:i()}}setTimeout(r,e)})}const mo={[qa]:qa,[Ya]:$a,[Ja]:Ja,[$i]:Ka,[ja]:ja,[$a]:Ya,[t2]:t2,[Ka]:$i};class hi{addEventListener(t,e){this._listeners===void 0&&(this._listeners={});const i=this._listeners;i[t]===void 0&&(i[t]=[]),i[t].indexOf(e)===-1&&i[t].push(e)}hasEventListener(t,e){const i=this._listeners;return i===void 0?!1:i[t]!==void 0&&i[t].indexOf(e)!==-1}removeEventListener(t,e){const i=this._listeners;if(i===void 0)return;const a=i[t];if(a!==void 0){const r=a.indexOf(e);r!==-1&&a.splice(r,1)}}dispatchEvent(t){const e=this._listeners;if(e===void 0)return;const i=e[t.type];if(i!==void 0){t.target=this;const a=i.slice(0);for(let r=0,o=a.length;r<o;r++)a[r].call(this,t);t.target=null}}}const Fe=["00","01","02","03","04","05","06","07","08","09","0a","0b","0c","0d","0e","0f","10","11","12","13","14","15","16","17","18","19","1a","1b","1c","1d","1e","1f","20","21","22","23","24","25","26","27","28","29","2a","2b","2c","2d","2e","2f","30","31","32","33","34","35","36","37","38","39","3a","3b","3c","3d","3e","3f","40","41","42","43","44","45","46","47","48","49","4a","4b","4c","4d","4e","4f","50","51","52","53","54","55","56","57","58","59","5a","5b","5c","5d","5e","5f","60","61","62","63","64","65","66","67","68","69","6a","6b","6c","6d","6e","6f","70","71","72","73","74","75","76","77","78","79","7a","7b","7c","7d","7e","7f","80","81","82","83","84","85","86","87","88","89","8a","8b","8c","8d","8e","8f","90","91","92","93","94","95","96","97","98","99","9a","9b","9c","9d","9e","9f","a0","a1","a2","a3","a4","a5","a6","a7","a8","a9","aa","ab","ac","ad","ae","af","b0","b1","b2","b3","b4","b5","b6","b7","b8","b9","ba","bb","bc","bd","be","bf","c0","c1","c2","c3","c4","c5","c6","c7","c8","c9","ca","cb","cc","cd","ce","cf","d0","d1","d2","d3","d4","d5","d6","d7","d8","d9","da","db","dc","dd","de","df","e0","e1","e2","e3","e4","e5","e6","e7","e8","e9","ea","eb","ec","ed","ee","ef","f0","f1","f2","f3","f4","f5","f6","f7","f8","f9","fa","fb","fc","fd","fe","ff"],xa=Math.PI/180,H2=180/Math.PI;function ci(){const s=Math.random()*4294967295|0,t=Math.random()*4294967295|0,e=Math.random()*4294967295|0,i=Math.random()*4294967295|0;return(Fe[s&255]+Fe[s>>8&255]+Fe[s>>16&255]+Fe[s>>24&255]+"-"+Fe[t&255]+Fe[t>>8&255]+"-"+Fe[t>>16&15|64]+Fe[t>>24&255]+"-"+Fe[e&63|128]+Fe[e>>8&255]+"-"+Fe[e>>16&255]+Fe[e>>24&255]+Fe[i&255]+Fe[i>>8&255]+Fe[i>>16&255]+Fe[i>>24&255]).toLowerCase()}function ne(s,t,e){return Math.max(t,Math.min(e,s))}function fo(s,t){return(s%t+t)%t}function _a(s,t,e){return(1-e)*s+e*t}function To(s){return Math.pow(2,Math.floor(Math.log(s)/Math.LN2))}function sa(s){switch(s.constructor){case Uint32Array:return 4294967295;case Uint16Array:return 65535;case Uint8Array:case Uint8ClampedArray:return 255;case Int32Array:return 2147483647;case Int16Array:return 32767;case Int8Array:return 127;default:return}}function Ir(s,t){if(t.constructor===Float32Array)return s;const e=sa(t);if(e===void 0)throw new Error("THREE.MathUtils: Invalid component type.");return Math.max(s/e,-1)}function Nr(s,t){if(t.constructor===Float32Array)return s;const e=sa(t);if(e===void 0)throw new Error("THREE.MathUtils: Invalid component type.");return Math.round(s*e)}const Y2=class Y2{constructor(t=0,e=0){this.x=t,this.y=e}get width(){return this.x}set width(t){this.x=t}get height(){return this.y}set height(t){this.y=t}set(t,e){return this.x=t,this.y=e,this}setScalar(t){return this.x=t,this.y=t,this}setX(t){return this.x=t,this}setY(t){return this.y=t,this}setComponent(t,e){switch(t){case 0:this.x=e;break;case 1:this.y=e;break;default:throw new Error("THREE.Vector2: index is out of range: "+t)}return this}getComponent(t){switch(t){case 0:return this.x;case 1:return this.y;default:throw new Error("THREE.Vector2: index is out of range: "+t)}}clone(){return new this.constructor(this.x,this.y)}copy(t){return this.x=t.x,this.y=t.y,this}add(t){return this.x+=t.x,this.y+=t.y,this}addScalar(t){return this.x+=t,this.y+=t,this}addVectors(t,e){return this.x=t.x+e.x,this.y=t.y+e.y,this}addScaledVector(t,e){return this.x+=t.x*e,this.y+=t.y*e,this}sub(t){return this.x-=t.x,this.y-=t.y,this}subScalar(t){return this.x-=t,this.y-=t,this}subVectors(t,e){return this.x=t.x-e.x,this.y=t.y-e.y,this}multiply(t){return this.x*=t.x,this.y*=t.y,this}multiplyScalar(t){return this.x*=t,this.y*=t,this}divide(t){return this.x/=t.x,this.y/=t.y,this}divideScalar(t){return this.multiplyScalar(1/t)}applyMatrix3(t){const e=this.x,i=this.y,a=t.elements;return this.x=a[0]*e+a[3]*i+a[6],this.y=a[1]*e+a[4]*i+a[7],this}min(t){return this.x=Math.min(this.x,t.x),this.y=Math.min(this.y,t.y),this}max(t){return this.x=Math.max(this.x,t.x),this.y=Math.max(this.y,t.y),this}clamp(t,e){return this.x=ne(this.x,t.x,e.x),this.y=ne(this.y,t.y,e.y),this}clampScalar(t,e){return this.x=ne(this.x,t,e),this.y=ne(this.y,t,e),this}clampLength(t,e){const i=this.length();return this.divideScalar(i||1).multiplyScalar(ne(i,t,e))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this}negate(){return this.x=-this.x,this.y=-this.y,this}dot(t){return this.x*t.x+this.y*t.y}cross(t){return this.x*t.y-this.y*t.x}lengthSq(){return this.x*this.x+this.y*this.y}length(){return Math.sqrt(this.x*this.x+this.y*this.y)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)}normalize(){return this.divideScalar(this.length()||1)}angle(){return Math.atan2(-this.y,-this.x)+Math.PI}angleTo(t){const e=Math.sqrt(this.lengthSq()*t.lengthSq());if(e===0)return Math.PI/2;const i=this.dot(t)/e;return Math.acos(ne(i,-1,1))}distanceTo(t){return Math.sqrt(this.distanceToSquared(t))}distanceToSquared(t){const e=this.x-t.x,i=this.y-t.y;return e*e+i*i}manhattanDistanceTo(t){return Math.abs(this.x-t.x)+Math.abs(this.y-t.y)}setLength(t){return this.normalize().multiplyScalar(t)}lerp(t,e){return this.x+=(t.x-this.x)*e,this.y+=(t.y-this.y)*e,this}lerpVectors(t,e,i){return this.x=t.x+(e.x-t.x)*i,this.y=t.y+(e.y-t.y)*i,this}equals(t){return t.x===this.x&&t.y===this.y}fromArray(t,e=0){return this.x=t[e],this.y=t[e+1],this}toArray(t=[],e=0){return t[e]=this.x,t[e+1]=this.y,t}fromBufferAttribute(t,e){return this.x=t.getX(e),this.y=t.getY(e),this}rotateAround(t,e){const i=Math.cos(e),a=Math.sin(e),r=this.x-t.x,o=this.y-t.y;return this.x=r*i-o*a+t.x,this.y=r*a+o*i+t.y,this}random(){return this.x=Math.random(),this.y=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y}};Y2.prototype.isVector2=!0;let Wt=Y2;class ui{constructor(t=0,e=0,i=0,a=1){this.isQuaternion=!0,this._x=t,this._y=e,this._z=i,this._w=a}static slerpFlat(t,e,i,a,r,o,l){let h=i[a+0],d=i[a+1],p=i[a+2],T=i[a+3],u=r[o+0],f=r[o+1],x=r[o+2],w=r[o+3];if(T!==w||h!==u||d!==f||p!==x){let m=h*u+d*f+p*x+T*w;m<0&&(u=-u,f=-f,x=-x,w=-w,m=-m);let c=1-l;if(m<.9995){const M=Math.acos(m),S=Math.sin(M);c=Math.sin(c*M)/S,l=Math.sin(l*M)/S,h=h*c+u*l,d=d*c+f*l,p=p*c+x*l,T=T*c+w*l}else{h=h*c+u*l,d=d*c+f*l,p=p*c+x*l,T=T*c+w*l;const M=1/Math.sqrt(h*h+d*d+p*p+T*T);h*=M,d*=M,p*=M,T*=M}}t[e]=h,t[e+1]=d,t[e+2]=p,t[e+3]=T}static multiplyQuaternionsFlat(t,e,i,a,r,o){const l=i[a],h=i[a+1],d=i[a+2],p=i[a+3],T=r[o],u=r[o+1],f=r[o+2],x=r[o+3];return t[e]=l*x+p*T+h*f-d*u,t[e+1]=h*x+p*u+d*T-l*f,t[e+2]=d*x+p*f+l*u-h*T,t[e+3]=p*x-l*T-h*u-d*f,t}get x(){return this._x}set x(t){this._x=t,this._onChangeCallback()}get y(){return this._y}set y(t){this._y=t,this._onChangeCallback()}get z(){return this._z}set z(t){this._z=t,this._onChangeCallback()}get w(){return this._w}set w(t){this._w=t,this._onChangeCallback()}set(t,e,i,a){return this._x=t,this._y=e,this._z=i,this._w=a,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._w)}copy(t){return this._x=t.x,this._y=t.y,this._z=t.z,this._w=t.w,this._onChangeCallback(),this}setFromEuler(t,e=!0){const i=t._x,a=t._y,r=t._z,o=t._order,l=Math.cos,h=Math.sin,d=l(i/2),p=l(a/2),T=l(r/2),u=h(i/2),f=h(a/2),x=h(r/2);switch(o){case"XYZ":this._x=u*p*T+d*f*x,this._y=d*f*T-u*p*x,this._z=d*p*x+u*f*T,this._w=d*p*T-u*f*x;break;case"YXZ":this._x=u*p*T+d*f*x,this._y=d*f*T-u*p*x,this._z=d*p*x-u*f*T,this._w=d*p*T+u*f*x;break;case"ZXY":this._x=u*p*T-d*f*x,this._y=d*f*T+u*p*x,this._z=d*p*x+u*f*T,this._w=d*p*T-u*f*x;break;case"ZYX":this._x=u*p*T-d*f*x,this._y=d*f*T+u*p*x,this._z=d*p*x-u*f*T,this._w=d*p*T+u*f*x;break;case"YZX":this._x=u*p*T+d*f*x,this._y=d*f*T+u*p*x,this._z=d*p*x-u*f*T,this._w=d*p*T-u*f*x;break;case"XZY":this._x=u*p*T-d*f*x,this._y=d*f*T-u*p*x,this._z=d*p*x+u*f*T,this._w=d*p*T+u*f*x;break;default:Ut("Quaternion: .setFromEuler() encountered an unknown order: "+o)}return e===!0&&this._onChangeCallback(),this}setFromAxisAngle(t,e){const i=e/2,a=Math.sin(i);return this._x=t.x*a,this._y=t.y*a,this._z=t.z*a,this._w=Math.cos(i),this._onChangeCallback(),this}setFromRotationMatrix(t){const e=t.elements,i=e[0],a=e[4],r=e[8],o=e[1],l=e[5],h=e[9],d=e[2],p=e[6],T=e[10],u=i+l+T;if(u>0){const f=.5/Math.sqrt(u+1);this._w=.25/f,this._x=(p-h)*f,this._y=(r-d)*f,this._z=(o-a)*f}else if(i>l&&i>T){const f=2*Math.sqrt(1+i-l-T);this._w=(p-h)/f,this._x=.25*f,this._y=(a+o)/f,this._z=(r+d)/f}else if(l>T){const f=2*Math.sqrt(1+l-i-T);this._w=(r-d)/f,this._x=(a+o)/f,this._y=.25*f,this._z=(h+p)/f}else{const f=2*Math.sqrt(1+T-i-l);this._w=(o-a)/f,this._x=(r+d)/f,this._y=(h+p)/f,this._z=.25*f}return this._onChangeCallback(),this}setFromUnitVectors(t,e){let i=t.dot(e)+1;return i<1e-8?(i=0,Math.abs(t.x)>Math.abs(t.z)?(this._x=-t.y,this._y=t.x,this._z=0,this._w=i):(this._x=0,this._y=-t.z,this._z=t.y,this._w=i)):(this._x=t.y*e.z-t.z*e.y,this._y=t.z*e.x-t.x*e.z,this._z=t.x*e.y-t.y*e.x,this._w=i),this.normalize()}angleTo(t){return 2*Math.acos(Math.abs(ne(this.dot(t),-1,1)))}rotateTowards(t,e){const i=this.angleTo(t);if(i===0)return this;const a=Math.min(1,e/i);return this.slerp(t,a),this}identity(){return this.set(0,0,0,1)}invert(){return this.conjugate()}conjugate(){return this._x*=-1,this._y*=-1,this._z*=-1,this._onChangeCallback(),this}dot(t){return this._x*t._x+this._y*t._y+this._z*t._z+this._w*t._w}lengthSq(){return this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w}length(){return Math.sqrt(this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w)}normalize(){let t=this.length();return t===0?(this._x=0,this._y=0,this._z=0,this._w=1):(t=1/t,this._x=this._x*t,this._y=this._y*t,this._z=this._z*t,this._w=this._w*t),this._onChangeCallback(),this}multiply(t){return this.multiplyQuaternions(this,t)}premultiply(t){return this.multiplyQuaternions(t,this)}multiplyQuaternions(t,e){const i=t._x,a=t._y,r=t._z,o=t._w,l=e._x,h=e._y,d=e._z,p=e._w;return this._x=i*p+o*l+a*d-r*h,this._y=a*p+o*h+r*l-i*d,this._z=r*p+o*d+i*h-a*l,this._w=o*p-i*l-a*h-r*d,this._onChangeCallback(),this}slerp(t,e){let i=t._x,a=t._y,r=t._z,o=t._w,l=this.dot(t);l<0&&(i=-i,a=-a,r=-r,o=-o,l=-l);let h=1-e;if(l<.9995){const d=Math.acos(l),p=Math.sin(d);h=Math.sin(h*d)/p,e=Math.sin(e*d)/p,this._x=this._x*h+i*e,this._y=this._y*h+a*e,this._z=this._z*h+r*e,this._w=this._w*h+o*e,this._onChangeCallback()}else this._x=this._x*h+i*e,this._y=this._y*h+a*e,this._z=this._z*h+r*e,this._w=this._w*h+o*e,this.normalize();return this}slerpQuaternions(t,e,i){return this.copy(t).slerp(e,i)}random(){const t=2*Math.PI*Math.random(),e=2*Math.PI*Math.random(),i=Math.random(),a=Math.sqrt(1-i),r=Math.sqrt(i);return this.set(a*Math.sin(t),a*Math.cos(t),r*Math.sin(e),r*Math.cos(e))}equals(t){return t._x===this._x&&t._y===this._y&&t._z===this._z&&t._w===this._w}fromArray(t,e=0){return this._x=t[e],this._y=t[e+1],this._z=t[e+2],this._w=t[e+3],this._onChangeCallback(),this}toArray(t=[],e=0){return t[e]=this._x,t[e+1]=this._y,t[e+2]=this._z,t[e+3]=this._w,t}fromBufferAttribute(t,e){return this._x=t.getX(e),this._y=t.getY(e),this._z=t.getZ(e),this._w=t.getW(e),this._onChangeCallback(),this}toJSON(){return this.toArray()}_onChange(t){return this._onChangeCallback=t,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._w}}const J2=class J2{constructor(t=0,e=0,i=0){this.x=t,this.y=e,this.z=i}set(t,e,i){return i===void 0&&(i=this.z),this.x=t,this.y=e,this.z=i,this}setScalar(t){return this.x=t,this.y=t,this.z=t,this}setX(t){return this.x=t,this}setY(t){return this.y=t,this}setZ(t){return this.z=t,this}setComponent(t,e){switch(t){case 0:this.x=e;break;case 1:this.y=e;break;case 2:this.z=e;break;default:throw new Error("THREE.Vector3: index is out of range: "+t)}return this}getComponent(t){switch(t){case 0:return this.x;case 1:return this.y;case 2:return this.z;default:throw new Error("THREE.Vector3: index is out of range: "+t)}}clone(){return new this.constructor(this.x,this.y,this.z)}copy(t){return this.x=t.x,this.y=t.y,this.z=t.z,this}add(t){return this.x+=t.x,this.y+=t.y,this.z+=t.z,this}addScalar(t){return this.x+=t,this.y+=t,this.z+=t,this}addVectors(t,e){return this.x=t.x+e.x,this.y=t.y+e.y,this.z=t.z+e.z,this}addScaledVector(t,e){return this.x+=t.x*e,this.y+=t.y*e,this.z+=t.z*e,this}sub(t){return this.x-=t.x,this.y-=t.y,this.z-=t.z,this}subScalar(t){return this.x-=t,this.y-=t,this.z-=t,this}subVectors(t,e){return this.x=t.x-e.x,this.y=t.y-e.y,this.z=t.z-e.z,this}multiply(t){return this.x*=t.x,this.y*=t.y,this.z*=t.z,this}multiplyScalar(t){return this.x*=t,this.y*=t,this.z*=t,this}multiplyVectors(t,e){return this.x=t.x*e.x,this.y=t.y*e.y,this.z=t.z*e.z,this}applyEuler(t){return this.applyQuaternion(g1.setFromEuler(t))}applyAxisAngle(t,e){return this.applyQuaternion(g1.setFromAxisAngle(t,e))}applyMatrix3(t){const e=this.x,i=this.y,a=this.z,r=t.elements;return this.x=r[0]*e+r[3]*i+r[6]*a,this.y=r[1]*e+r[4]*i+r[7]*a,this.z=r[2]*e+r[5]*i+r[8]*a,this}applyNormalMatrix(t){return this.applyMatrix3(t).normalize()}applyMatrix4(t){const e=this.x,i=this.y,a=this.z,r=t.elements,o=1/(r[3]*e+r[7]*i+r[11]*a+r[15]);return this.x=(r[0]*e+r[4]*i+r[8]*a+r[12])*o,this.y=(r[1]*e+r[5]*i+r[9]*a+r[13])*o,this.z=(r[2]*e+r[6]*i+r[10]*a+r[14])*o,this}applyQuaternion(t){const e=this.x,i=this.y,a=this.z,r=t.x,o=t.y,l=t.z,h=t.w,d=2*(o*a-l*i),p=2*(l*e-r*a),T=2*(r*i-o*e);return this.x=e+h*d+o*T-l*p,this.y=i+h*p+l*d-r*T,this.z=a+h*T+r*p-o*d,this}project(t){return this.applyMatrix4(t.matrixWorldInverse).applyMatrix4(t.projectionMatrix)}unproject(t){return this.applyMatrix4(t.projectionMatrixInverse).applyMatrix4(t.matrixWorld)}transformDirection(t){const e=this.x,i=this.y,a=this.z,r=t.elements;return this.x=r[0]*e+r[4]*i+r[8]*a,this.y=r[1]*e+r[5]*i+r[9]*a,this.z=r[2]*e+r[6]*i+r[10]*a,this.normalize()}divide(t){return this.x/=t.x,this.y/=t.y,this.z/=t.z,this}divideScalar(t){return this.multiplyScalar(1/t)}min(t){return this.x=Math.min(this.x,t.x),this.y=Math.min(this.y,t.y),this.z=Math.min(this.z,t.z),this}max(t){return this.x=Math.max(this.x,t.x),this.y=Math.max(this.y,t.y),this.z=Math.max(this.z,t.z),this}clamp(t,e){return this.x=ne(this.x,t.x,e.x),this.y=ne(this.y,t.y,e.y),this.z=ne(this.z,t.z,e.z),this}clampScalar(t,e){return this.x=ne(this.x,t,e),this.y=ne(this.y,t,e),this.z=ne(this.z,t,e),this}clampLength(t,e){const i=this.length();return this.divideScalar(i||1).multiplyScalar(ne(i,t,e))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this}dot(t){return this.x*t.x+this.y*t.y+this.z*t.z}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)}normalize(){return this.divideScalar(this.length()||1)}setLength(t){return this.normalize().multiplyScalar(t)}lerp(t,e){return this.x+=(t.x-this.x)*e,this.y+=(t.y-this.y)*e,this.z+=(t.z-this.z)*e,this}lerpVectors(t,e,i){return this.x=t.x+(e.x-t.x)*i,this.y=t.y+(e.y-t.y)*i,this.z=t.z+(e.z-t.z)*i,this}cross(t){return this.crossVectors(this,t)}crossVectors(t,e){const i=t.x,a=t.y,r=t.z,o=e.x,l=e.y,h=e.z;return this.x=a*h-r*l,this.y=r*o-i*h,this.z=i*l-a*o,this}projectOnVector(t){const e=t.lengthSq();if(e===0)return this.set(0,0,0);const i=t.dot(this)/e;return this.copy(t).multiplyScalar(i)}projectOnPlane(t){return va.copy(this).projectOnVector(t),this.sub(va)}reflect(t){return this.sub(va.copy(t).multiplyScalar(2*this.dot(t)))}angleTo(t){const e=Math.sqrt(this.lengthSq()*t.lengthSq());if(e===0)return Math.PI/2;const i=this.dot(t)/e;return Math.acos(ne(i,-1,1))}distanceTo(t){return Math.sqrt(this.distanceToSquared(t))}distanceToSquared(t){const e=this.x-t.x,i=this.y-t.y,a=this.z-t.z;return e*e+i*i+a*a}manhattanDistanceTo(t){return Math.abs(this.x-t.x)+Math.abs(this.y-t.y)+Math.abs(this.z-t.z)}setFromSpherical(t){return this.setFromSphericalCoords(t.radius,t.phi,t.theta)}setFromSphericalCoords(t,e,i){const a=Math.sin(e)*t;return this.x=a*Math.sin(i),this.y=Math.cos(e)*t,this.z=a*Math.cos(i),this}setFromCylindrical(t){return this.setFromCylindricalCoords(t.radius,t.theta,t.y)}setFromCylindricalCoords(t,e,i){return this.x=t*Math.sin(e),this.y=i,this.z=t*Math.cos(e),this}setFromMatrixPosition(t){const e=t.elements;return this.x=e[12],this.y=e[13],this.z=e[14],this}setFromMatrixScale(t){const e=this.setFromMatrixColumn(t,0).length(),i=this.setFromMatrixColumn(t,1).length(),a=this.setFromMatrixColumn(t,2).length();return this.x=e,this.y=i,this.z=a,this}setFromMatrixColumn(t,e){return this.fromArray(t.elements,e*4)}setFromMatrix3Column(t,e){return this.fromArray(t.elements,e*3)}setFromEuler(t){return this.x=t._x,this.y=t._y,this.z=t._z,this}setFromColor(t){return this.x=t.r,this.y=t.g,this.z=t.b,this}equals(t){return t.x===this.x&&t.y===this.y&&t.z===this.z}fromArray(t,e=0){return this.x=t[e],this.y=t[e+1],this.z=t[e+2],this}toArray(t=[],e=0){return t[e]=this.x,t[e+1]=this.y,t[e+2]=this.z,t}fromBufferAttribute(t,e){return this.x=t.getX(e),this.y=t.getY(e),this.z=t.getZ(e),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this}randomDirection(){const t=Math.random()*Math.PI*2,e=Math.random()*2-1,i=Math.sqrt(1-e*e);return this.x=i*Math.cos(t),this.y=e,this.z=i*Math.sin(t),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z}};J2.prototype.isVector3=!0;let N=J2;const va=new N,g1=new ui,K2=class K2{constructor(t,e,i,a,r,o,l,h,d){this.elements=[1,0,0,0,1,0,0,0,1],t!==void 0&&this.set(t,e,i,a,r,o,l,h,d)}set(t,e,i,a,r,o,l,h,d){const p=this.elements;return p[0]=t,p[1]=a,p[2]=l,p[3]=e,p[4]=r,p[5]=h,p[6]=i,p[7]=o,p[8]=d,this}identity(){return this.set(1,0,0,0,1,0,0,0,1),this}copy(t){const e=this.elements,i=t.elements;return e[0]=i[0],e[1]=i[1],e[2]=i[2],e[3]=i[3],e[4]=i[4],e[5]=i[5],e[6]=i[6],e[7]=i[7],e[8]=i[8],this}extractBasis(t,e,i){return t.setFromMatrix3Column(this,0),e.setFromMatrix3Column(this,1),i.setFromMatrix3Column(this,2),this}setFromMatrix4(t){const e=t.elements;return this.set(e[0],e[4],e[8],e[1],e[5],e[9],e[2],e[6],e[10]),this}multiply(t){return this.multiplyMatrices(this,t)}premultiply(t){return this.multiplyMatrices(t,this)}multiplyMatrices(t,e){const i=t.elements,a=e.elements,r=this.elements,o=i[0],l=i[3],h=i[6],d=i[1],p=i[4],T=i[7],u=i[2],f=i[5],x=i[8],w=a[0],m=a[3],c=a[6],M=a[1],S=a[4],E=a[7],A=a[2],k=a[5],Q=a[8];return r[0]=o*w+l*M+h*A,r[3]=o*m+l*S+h*k,r[6]=o*c+l*E+h*Q,r[1]=d*w+p*M+T*A,r[4]=d*m+p*S+T*k,r[7]=d*c+p*E+T*Q,r[2]=u*w+f*M+x*A,r[5]=u*m+f*S+x*k,r[8]=u*c+f*E+x*Q,this}multiplyScalar(t){const e=this.elements;return e[0]*=t,e[3]*=t,e[6]*=t,e[1]*=t,e[4]*=t,e[7]*=t,e[2]*=t,e[5]*=t,e[8]*=t,this}determinant(){const t=this.elements,e=t[0],i=t[1],a=t[2],r=t[3],o=t[4],l=t[5],h=t[6],d=t[7],p=t[8];return e*o*p-e*l*d-i*r*p+i*l*h+a*r*d-a*o*h}invert(){const t=this.elements,e=t[0],i=t[1],a=t[2],r=t[3],o=t[4],l=t[5],h=t[6],d=t[7],p=t[8],T=p*o-l*d,u=l*h-p*r,f=d*r-o*h,x=e*T+i*u+a*f;if(x===0)return this.set(0,0,0,0,0,0,0,0,0);const w=1/x;return t[0]=T*w,t[1]=(a*d-p*i)*w,t[2]=(l*i-a*o)*w,t[3]=u*w,t[4]=(p*e-a*h)*w,t[5]=(a*r-l*e)*w,t[6]=f*w,t[7]=(i*h-d*e)*w,t[8]=(o*e-i*r)*w,this}transpose(){let t;const e=this.elements;return t=e[1],e[1]=e[3],e[3]=t,t=e[2],e[2]=e[6],e[6]=t,t=e[5],e[5]=e[7],e[7]=t,this}getNormalMatrix(t){return this.setFromMatrix4(t).invert().transpose()}transposeIntoArray(t){const e=this.elements;return t[0]=e[0],t[1]=e[3],t[2]=e[6],t[3]=e[1],t[4]=e[4],t[5]=e[7],t[6]=e[2],t[7]=e[5],t[8]=e[8],this}setUvTransform(t,e,i,a,r,o,l){const h=Math.cos(r),d=Math.sin(r);return this.set(i*h,i*d,-i*(h*o+d*l)+o+t,-a*d,a*h,-a*(-d*o+h*l)+l+e,0,0,1),this}scale(t,e){return zs("Matrix3: .scale() is deprecated. Use .makeScale() instead."),this.premultiply(wa.makeScale(t,e)),this}rotate(t){return zs("Matrix3: .rotate() is deprecated. Use .makeRotation() instead."),this.premultiply(wa.makeRotation(-t)),this}translate(t,e){return zs("Matrix3: .translate() is deprecated. Use .makeTranslation() instead."),this.premultiply(wa.makeTranslation(t,e)),this}makeTranslation(t,e){return t.isVector2?this.set(1,0,t.x,0,1,t.y,0,0,1):this.set(1,0,t,0,1,e,0,0,1),this}makeRotation(t){const e=Math.cos(t),i=Math.sin(t);return this.set(e,-i,0,i,e,0,0,0,1),this}makeScale(t,e){return this.set(t,0,0,0,e,0,0,0,1),this}equals(t){const e=this.elements,i=t.elements;for(let a=0;a<9;a++)if(e[a]!==i[a])return!1;return!0}fromArray(t,e=0){for(let i=0;i<9;i++)this.elements[i]=t[i+e];return this}toArray(t=[],e=0){const i=this.elements;return t[e]=i[0],t[e+1]=i[1],t[e+2]=i[2],t[e+3]=i[3],t[e+4]=i[4],t[e+5]=i[5],t[e+6]=i[6],t[e+7]=i[7],t[e+8]=i[8],t}clone(){return new this.constructor().fromArray(this.elements)}};K2.prototype.isMatrix3=!0;let Ot=K2;const wa=new Ot,x1=new Ot().set(.4123908,.3575843,.1804808,.212639,.7151687,.0721923,.0193308,.1191948,.9505322),_1=new Ot().set(3.2409699,-1.5373832,-.4986108,-.9692436,1.8759675,.0415551,.0556301,-.203977,1.0569715);function Qo(){const s={enabled:!0,workingColorSpace:qs,spaces:{},convert:function(a,r,o){return this.enabled===!1||r===o||!r||!o||(this.spaces[r].transfer===le&&(a.r=Rn(a.r),a.g=Rn(a.g),a.b=Rn(a.b)),this.spaces[r].primaries!==this.spaces[o].primaries&&(a.applyMatrix3(this.spaces[r].toXYZ),a.applyMatrix3(this.spaces[o].fromXYZ)),this.spaces[o].transfer===le&&(a.r=Ri(a.r),a.g=Ri(a.g),a.b=Ri(a.b))),a},workingToColorSpace:function(a,r){return this.convert(a,this.workingColorSpace,r)},colorSpaceToWorking:function(a,r){return this.convert(a,r,this.workingColorSpace)},getPrimaries:function(a){return this.spaces[a].primaries},getTransfer:function(a){return a===Zn?js:this.spaces[a].transfer},getToneMappingMode:function(a){return this.spaces[a].outputColorSpaceConfig.toneMappingMode||"standard"},getLuminanceCoefficients:function(a,r=this.workingColorSpace){return a.fromArray(this.spaces[r].luminanceCoefficients)},define:function(a){Object.assign(this.spaces,a)},_getMatrix:function(a,r,o){return a.copy(this.spaces[o].fromXYZ).multiply(this.spaces[r].toXYZ)},_getDrawingBufferColorSpace:function(a){return this.spaces[a].outputColorSpaceConfig.drawingBufferColorSpace},_getUnpackColorSpace:function(a=this.workingColorSpace){return this.spaces[a].workingColorSpaceConfig.unpackColorSpace}},t=[.64,.33,.3,.6,.15,.06],e=[.2126,.7152,.0722],i=[.3127,.329];return s.define({[qs]:{primaries:t,whitePoint:i,transfer:js,toXYZ:x1,fromXYZ:_1,luminanceCoefficients:e,workingColorSpaceConfig:{unpackColorSpace:tn},outputColorSpaceConfig:{drawingBufferColorSpace:tn}},[tn]:{primaries:t,whitePoint:i,transfer:le,toXYZ:x1,fromXYZ:_1,luminanceCoefficients:e,outputColorSpaceConfig:{drawingBufferColorSpace:tn}}}),s}const ee=Qo();function Rn(s){return s<.04045?s*.0773993808:Math.pow(s*.9478672986+.0521327014,2.4)}function Ri(s){return s<.0031308?s*12.92:1.055*Math.pow(s,.41666)-.055}let mi;class go{static getDataURL(t,e="image/png"){if(/^data:/i.test(t.src)||typeof HTMLCanvasElement>"u")return t.src;let i;if(t instanceof HTMLCanvasElement)i=t;else{mi===void 0&&(mi=Ys("canvas")),mi.width=t.width,mi.height=t.height;const a=mi.getContext("2d");t instanceof ImageData?a.putImageData(t,0,0):a.drawImage(t,0,0,t.width,t.height),i=mi}return i.toDataURL(e)}static sRGBToLinear(t){if(typeof HTMLImageElement<"u"&&t instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&t instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&t instanceof ImageBitmap){const e=Ys("canvas");e.width=t.width,e.height=t.height;const i=e.getContext("2d");i.drawImage(t,0,0,t.width,t.height);const a=i.getImageData(0,0,t.width,t.height),r=a.data;for(let o=0;o<r.length;o++)r[o]=Rn(r[o]/255)*255;return i.putImageData(a,0,0),e}else if(t.data){const e=t.data.slice(0);for(let i=0;i<e.length;i++)e instanceof Uint8Array||e instanceof Uint8ClampedArray?e[i]=Math.floor(Rn(e[i]/255)*255):e[i]=Rn(e[i]);return{data:e,width:t.width,height:t.height}}else return Ut("ImageUtils.sRGBToLinear(): Unsupported image type. No color space conversion applied."),t}}let xo=0;class G2{constructor(t=null){this.isTextureSource=!0,Object.defineProperty(this,"id",{value:xo++}),this.uuid=ci(),this.data=t,this.dataReady=!0,this.version=0}getSize(t){const e=this.data;return typeof HTMLVideoElement<"u"&&e instanceof HTMLVideoElement?t.set(e.videoWidth,e.videoHeight,0):typeof VideoFrame<"u"&&e instanceof VideoFrame?t.set(e.displayWidth,e.displayHeight,0):e!==null?t.set(e.width||0,e.height||0,e.depth||0):t.set(0,0,0),t}set needsUpdate(t){t===!0&&this.version++}toJSON(t){const e=t===void 0||typeof t=="string";if(!e&&t.images[this.uuid]!==void 0)return t.images[this.uuid];const i={uuid:this.uuid,url:""},a=this.data;if(a!==null){let r;if(Array.isArray(a)){r=[];for(let o=0,l=a.length;o<l;o++)a[o].isDataTexture?r.push(ya(a[o].image)):r.push(ya(a[o]))}else r=ya(a);i.url=r}return e||(t.images[this.uuid]=i),i}}function ya(s){return typeof HTMLImageElement<"u"&&s instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&s instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&s instanceof ImageBitmap?go.getDataURL(s):s.data?{data:Array.from(s.data),width:s.width,height:s.height,type:s.data.constructor.name}:(Ut("Texture: Unable to serialize Texture."),{})}let _o=0;const Ma=new N;class Ie extends hi{constructor(t=Ie.DEFAULT_IMAGE,e=Ie.DEFAULT_MAPPING,i=Cn,a=Cn,r=ze,o=Xn,l=gn,h=qe,d=Ie.DEFAULT_ANISOTROPY,p=Zn){super(),this.isTexture=!0,Object.defineProperty(this,"id",{value:_o++}),this.uuid=ci(),this.name="",this.source=new G2(t),this.mipmaps=[],this.mapping=e,this.channel=0,this.wrapS=i,this.wrapT=a,this.magFilter=r,this.minFilter=o,this.anisotropy=d,this.format=l,this.internalFormat=null,this.type=h,this.offset=new Wt(0,0),this.repeat=new Wt(1,1),this.center=new Wt(0,0),this.rotation=0,this.matrixAutoUpdate=!0,this.matrix=new Ot,this.generateMipmaps=!0,this.mipmapsAutoUpdate=!0,this.premultiplyAlpha=!1,this.flipY=!0,this.unpackAlignment=4,this.colorSpace=p,this.userData={},this.updateRanges=[],this.version=0,this.onUpdate=null,this.renderTarget=null,this.isRenderTargetTexture=!1,this.isArrayTexture=!!(t&&t.depth&&t.depth>1),this.pmremVersion=0,this.isPMREMTexture=!1,this.normalized=!1}get width(){return this.source.getSize(Ma).x}get height(){return this.source.getSize(Ma).y}get depth(){return this.source.getSize(Ma).z}get image(){return this.source.data}set image(t){this.source.data=t}updateMatrix(){this.matrix.setUvTransform(this.offset.x,this.offset.y,this.repeat.x,this.repeat.y,this.rotation,this.center.x,this.center.y)}addUpdateRange(t,e){this.updateRanges.push({start:t,count:e})}clearUpdateRanges(){this.updateRanges.length=0}clone(){return new this.constructor().copy(this)}copy(t){return this.name=t.name,this.source=t.source,this.mipmaps=t.mipmaps.slice(0),this.mapping=t.mapping,this.channel=t.channel,this.wrapS=t.wrapS,this.wrapT=t.wrapT,this.magFilter=t.magFilter,this.minFilter=t.minFilter,this.anisotropy=t.anisotropy,this.format=t.format,this.internalFormat=t.internalFormat,this.type=t.type,this.normalized=t.normalized,this.offset.copy(t.offset),this.repeat.copy(t.repeat),this.center.copy(t.center),this.rotation=t.rotation,this.matrixAutoUpdate=t.matrixAutoUpdate,this.matrix.copy(t.matrix),this.generateMipmaps=t.generateMipmaps,this.mipmapsAutoUpdate=t.mipmapsAutoUpdate,this.premultiplyAlpha=t.premultiplyAlpha,this.flipY=t.flipY,this.unpackAlignment=t.unpackAlignment,this.colorSpace=t.colorSpace,this.renderTarget=t.renderTarget,this.isRenderTargetTexture=t.isRenderTargetTexture,this.isPMREMTexture=t.isPMREMTexture,this.isArrayTexture=t.isArrayTexture,this.userData=JSON.parse(JSON.stringify(t.userData)),this.needsUpdate=!0,this}setValues(t){for(const e in t){const i=t[e];if(i===void 0){Ut(`Texture.setValues(): parameter '${e}' has value of undefined.`);continue}const a=this[e];if(a===void 0){Ut(`Texture.setValues(): property '${e}' does not exist.`);continue}a&&i&&a.isVector2&&i.isVector2||a&&i&&a.isVector3&&i.isVector3||a&&i&&a.isMatrix3&&i.isMatrix3?a.copy(i):this[e]=i}}toJSON(t){const e=t===void 0||typeof t=="string";if(!e&&t.textures[this.uuid]!==void 0)return t.textures[this.uuid];const i={metadata:{version:4.7,type:"Texture",generator:"Texture.toJSON"},uuid:this.uuid,name:this.name,image:this.source.toJSON(t).uuid,mapping:this.mapping,channel:this.channel,repeat:[this.repeat.x,this.repeat.y],offset:[this.offset.x,this.offset.y],center:[this.center.x,this.center.y],rotation:this.rotation,wrap:[this.wrapS,this.wrapT],format:this.format,internalFormat:this.internalFormat,type:this.type,normalized:this.normalized,colorSpace:this.colorSpace,minFilter:this.minFilter,magFilter:this.magFilter,anisotropy:this.anisotropy,flipY:this.flipY,generateMipmaps:this.generateMipmaps,mipmapsAutoUpdate:this.mipmapsAutoUpdate,premultiplyAlpha:this.premultiplyAlpha,unpackAlignment:this.unpackAlignment};return Object.keys(this.userData).length>0&&(i.userData=this.userData),e||(t.textures[this.uuid]=i),i}dispose(){this.dispatchEvent({type:"dispose"})}transformUv(t){if(this.mapping!==Mr)return t;if(t.applyMatrix3(this.matrix),t.x<0||t.x>1)switch(this.wrapS){case e2:t.x=t.x-Math.floor(t.x);break;case Cn:t.x=t.x<0?0:1;break;case n2:Math.abs(Math.floor(t.x)%2)===1?t.x=Math.ceil(t.x)-t.x:t.x=t.x-Math.floor(t.x);break}if(t.y<0||t.y>1)switch(this.wrapT){case e2:t.y=t.y-Math.floor(t.y);break;case Cn:t.y=t.y<0?0:1;break;case n2:Math.abs(Math.floor(t.y)%2)===1?t.y=Math.ceil(t.y)-t.y:t.y=t.y-Math.floor(t.y);break}return this.flipY&&(t.y=1-t.y),t}set needsUpdate(t){t===!0&&(this.version++,this.source.needsUpdate=!0)}set needsPMREMUpdate(t){t===!0&&this.pmremVersion++}}Ie.DEFAULT_IMAGE=null;Ie.DEFAULT_MAPPING=Mr;Ie.DEFAULT_ANISOTROPY=1;const $2=class $2{constructor(t=0,e=0,i=0,a=1){this.x=t,this.y=e,this.z=i,this.w=a}get width(){return this.z}set width(t){this.z=t}get height(){return this.w}set height(t){this.w=t}set(t,e,i,a){return this.x=t,this.y=e,this.z=i,this.w=a,this}setScalar(t){return this.x=t,this.y=t,this.z=t,this.w=t,this}setX(t){return this.x=t,this}setY(t){return this.y=t,this}setZ(t){return this.z=t,this}setW(t){return this.w=t,this}setComponent(t,e){switch(t){case 0:this.x=e;break;case 1:this.y=e;break;case 2:this.z=e;break;case 3:this.w=e;break;default:throw new Error("THREE.Vector4: index is out of range: "+t)}return this}getComponent(t){switch(t){case 0:return this.x;case 1:return this.y;case 2:return this.z;case 3:return this.w;default:throw new Error("THREE.Vector4: index is out of range: "+t)}}clone(){return new this.constructor(this.x,this.y,this.z,this.w)}copy(t){return this.x=t.x,this.y=t.y,this.z=t.z,this.w=t.w!==void 0?t.w:1,this}add(t){return this.x+=t.x,this.y+=t.y,this.z+=t.z,this.w+=t.w,this}addScalar(t){return this.x+=t,this.y+=t,this.z+=t,this.w+=t,this}addVectors(t,e){return this.x=t.x+e.x,this.y=t.y+e.y,this.z=t.z+e.z,this.w=t.w+e.w,this}addScaledVector(t,e){return this.x+=t.x*e,this.y+=t.y*e,this.z+=t.z*e,this.w+=t.w*e,this}sub(t){return this.x-=t.x,this.y-=t.y,this.z-=t.z,this.w-=t.w,this}subScalar(t){return this.x-=t,this.y-=t,this.z-=t,this.w-=t,this}subVectors(t,e){return this.x=t.x-e.x,this.y=t.y-e.y,this.z=t.z-e.z,this.w=t.w-e.w,this}multiply(t){return this.x*=t.x,this.y*=t.y,this.z*=t.z,this.w*=t.w,this}multiplyScalar(t){return this.x*=t,this.y*=t,this.z*=t,this.w*=t,this}applyMatrix4(t){const e=this.x,i=this.y,a=this.z,r=this.w,o=t.elements;return this.x=o[0]*e+o[4]*i+o[8]*a+o[12]*r,this.y=o[1]*e+o[5]*i+o[9]*a+o[13]*r,this.z=o[2]*e+o[6]*i+o[10]*a+o[14]*r,this.w=o[3]*e+o[7]*i+o[11]*a+o[15]*r,this}divide(t){return this.x/=t.x,this.y/=t.y,this.z/=t.z,this.w/=t.w,this}divideScalar(t){return this.multiplyScalar(1/t)}setAxisAngleFromQuaternion(t){this.w=2*Math.acos(t.w);const e=Math.sqrt(1-t.w*t.w);return e<1e-4?(this.x=1,this.y=0,this.z=0):(this.x=t.x/e,this.y=t.y/e,this.z=t.z/e),this}setAxisAngleFromRotationMatrix(t){let e,i,a,r;const h=t.elements,d=h[0],p=h[4],T=h[8],u=h[1],f=h[5],x=h[9],w=h[2],m=h[6],c=h[10];if(Math.abs(p-u)<.01&&Math.abs(T-w)<.01&&Math.abs(x-m)<.01){if(Math.abs(p+u)<.1&&Math.abs(T+w)<.1&&Math.abs(x+m)<.1&&Math.abs(d+f+c-3)<.1)return this.set(1,0,0,0),this;e=Math.PI;const S=(d+1)/2,E=(f+1)/2,A=(c+1)/2,k=(p+u)/4,Q=(T+w)/4,y=(x+m)/4;return S>E&&S>A?S<.01?(i=0,a=.707106781,r=.707106781):(i=Math.sqrt(S),a=k/i,r=Q/i):E>A?E<.01?(i=.707106781,a=0,r=.707106781):(a=Math.sqrt(E),i=k/a,r=y/a):A<.01?(i=.707106781,a=.707106781,r=0):(r=Math.sqrt(A),i=Q/r,a=y/r),this.set(i,a,r,e),this}let M=Math.sqrt((m-x)*(m-x)+(T-w)*(T-w)+(u-p)*(u-p));return Math.abs(M)<.001&&(M=1),this.x=(m-x)/M,this.y=(T-w)/M,this.z=(u-p)/M,this.w=Math.acos((d+f+c-1)/2),this}setFromMatrixPosition(t){const e=t.elements;return this.x=e[12],this.y=e[13],this.z=e[14],this.w=e[15],this}min(t){return this.x=Math.min(this.x,t.x),this.y=Math.min(this.y,t.y),this.z=Math.min(this.z,t.z),this.w=Math.min(this.w,t.w),this}max(t){return this.x=Math.max(this.x,t.x),this.y=Math.max(this.y,t.y),this.z=Math.max(this.z,t.z),this.w=Math.max(this.w,t.w),this}clamp(t,e){return this.x=ne(this.x,t.x,e.x),this.y=ne(this.y,t.y,e.y),this.z=ne(this.z,t.z,e.z),this.w=ne(this.w,t.w,e.w),this}clampScalar(t,e){return this.x=ne(this.x,t,e),this.y=ne(this.y,t,e),this.z=ne(this.z,t,e),this.w=ne(this.w,t,e),this}clampLength(t,e){const i=this.length();return this.divideScalar(i||1).multiplyScalar(ne(i,t,e))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this.w=Math.floor(this.w),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this.w=Math.ceil(this.w),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this.w=Math.round(this.w),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this.w=Math.trunc(this.w),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this.w=-this.w,this}dot(t){return this.x*t.x+this.y*t.y+this.z*t.z+this.w*t.w}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)+Math.abs(this.w)}normalize(){return this.divideScalar(this.length()||1)}setLength(t){return this.normalize().multiplyScalar(t)}lerp(t,e){return this.x+=(t.x-this.x)*e,this.y+=(t.y-this.y)*e,this.z+=(t.z-this.z)*e,this.w+=(t.w-this.w)*e,this}lerpVectors(t,e,i){return this.x=t.x+(e.x-t.x)*i,this.y=t.y+(e.y-t.y)*i,this.z=t.z+(e.z-t.z)*i,this.w=t.w+(e.w-t.w)*i,this}equals(t){return t.x===this.x&&t.y===this.y&&t.z===this.z&&t.w===this.w}fromArray(t,e=0){return this.x=t[e],this.y=t[e+1],this.z=t[e+2],this.w=t[e+3],this}toArray(t=[],e=0){return t[e]=this.x,t[e+1]=this.y,t[e+2]=this.z,t[e+3]=this.w,t}fromBufferAttribute(t,e){return this.x=t.getX(e),this.y=t.getY(e),this.z=t.getZ(e),this.w=t.getW(e),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this.w=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z,yield this.w}};$2.prototype.isVector4=!0;let Qe=$2;class vo extends hi{constructor(t=1,e=1,i={}){super(),i=Object.assign({generateMipmaps:!1,internalFormat:null,minFilter:ze,depthBuffer:!0,stencilBuffer:!1,resolveColorBuffer:!0,resolveDepthBuffer:!0,resolveStencilBuffer:!0,storeMultisampledColorBuffer:!0,storeMultisampledDepthBuffer:!0,storeMultisampledStencilBuffer:!0,depthTexture:null,samples:0,count:1,depth:1,multiview:!1,useArrayDepthTexture:!1},i),this.isRenderTarget=!0,this.width=t,this.height=e,this.depth=i.depth,this.scissor=new Qe(0,0,t,e),this.scissorTest=!1,this.viewport=new Qe(0,0,t,e),this.textures=[];const a=i.count;for(let r=0;r<a;r++)this.textures[r]=new Ie({width:t,height:e,depth:i.depth}),this.textures[r].isRenderTargetTexture=!0,this.textures[r].renderTarget=this;this._setTextureOptions(i),this.depthBuffer=i.depthBuffer,this.stencilBuffer=i.stencilBuffer,this.resolveColorBuffer=i.resolveColorBuffer,this.resolveDepthBuffer=i.resolveDepthBuffer,this.resolveStencilBuffer=i.resolveStencilBuffer,this.storeMultisampledColorBuffer=i.storeMultisampledColorBuffer,this.storeMultisampledDepthBuffer=i.storeMultisampledDepthBuffer,this.storeMultisampledStencilBuffer=i.storeMultisampledStencilBuffer,this._depthTexture=null,this.depthTexture=i.depthTexture,this.samples=i.samples,this.multiview=i.multiview,this.useArrayDepthTexture=i.useArrayDepthTexture}_setTextureOptions(t={}){const e={minFilter:ze,generateMipmaps:!1,flipY:!1,internalFormat:null};t.mapping!==void 0&&(e.mapping=t.mapping),t.wrapS!==void 0&&(e.wrapS=t.wrapS),t.wrapT!==void 0&&(e.wrapT=t.wrapT),t.wrapR!==void 0&&(e.wrapR=t.wrapR),t.magFilter!==void 0&&(e.magFilter=t.magFilter),t.minFilter!==void 0&&(e.minFilter=t.minFilter),t.format!==void 0&&(e.format=t.format),t.type!==void 0&&(e.type=t.type),t.anisotropy!==void 0&&(e.anisotropy=t.anisotropy),t.colorSpace!==void 0&&(e.colorSpace=t.colorSpace),t.flipY!==void 0&&(e.flipY=t.flipY),t.generateMipmaps!==void 0&&(e.generateMipmaps=t.generateMipmaps),t.mipmapsAutoUpdate!==void 0&&(e.mipmapsAutoUpdate=t.mipmapsAutoUpdate),t.internalFormat!==void 0&&(e.internalFormat=t.internalFormat);for(let i=0;i<this.textures.length;i++)this.textures[i].setValues(e)}get texture(){return this.textures[0]}set texture(t){this.textures[0]=t}set depthTexture(t){this._depthTexture!==null&&this._depthTexture.renderTarget===this&&(this._depthTexture.renderTarget=null),t!==null&&t.renderTarget===null&&(t.renderTarget=this),this._depthTexture=t}get depthTexture(){return this._depthTexture}setSize(t,e,i=1){if(this.width!==t||this.height!==e||this.depth!==i){this.width=t,this.height=e,this.depth=i;for(let a=0,r=this.textures.length;a<r;a++)this.textures[a].image.width=t,this.textures[a].image.height=e,this.textures[a].image.depth=i,this.textures[a].isData3DTexture!==!0&&(this.textures[a].isArrayTexture=this.textures[a].image.depth>1);this.dispose()}this.viewport.set(0,0,t,e),this.scissor.set(0,0,t,e)}clone(){return new this.constructor().copy(this)}copy(t){this.width=t.width,this.height=t.height,this.depth=t.depth,this.scissor.copy(t.scissor),this.scissorTest=t.scissorTest,this.viewport.copy(t.viewport),this.textures.length=0;for(let e=0,i=t.textures.length;e<i;e++){this.textures[e]=t.textures[e].clone(),this.textures[e].isRenderTargetTexture=!0,this.textures[e].renderTarget=this;const a=Object.assign({},t.textures[e].image);this.textures[e].source=new G2(a)}if(this.depthBuffer=t.depthBuffer,this.stencilBuffer=t.stencilBuffer,this.resolveColorBuffer=t.resolveColorBuffer,this.resolveDepthBuffer=t.resolveDepthBuffer,this.resolveStencilBuffer=t.resolveStencilBuffer,this.storeMultisampledColorBuffer=t.storeMultisampledColorBuffer,this.storeMultisampledDepthBuffer=t.storeMultisampledDepthBuffer,this.storeMultisampledStencilBuffer=t.storeMultisampledStencilBuffer,t.depthTexture!==null)if(t.depthTexture.renderTarget===t){const e=t.depthTexture.clone();e.renderTarget=null,this.depthTexture=e}else this.depthTexture=t.depthTexture;else this.depthTexture=null;return this.samples=t.samples,this.multiview=t.multiview,this.useArrayDepthTexture=t.useArrayDepthTexture,this}dispose(){this.dispatchEvent({type:"dispose"})}}class xn extends vo{constructor(t=1,e=1,i={}){super(t,e,i),this.isWebGLRenderTarget=!0}}class Vr extends Ie{constructor(t=null,e=1,i=1,a=1){super(null),this.isDataArrayTexture=!0,this.image={data:t,width:e,height:i,depth:a},this.magFilter=Re,this.minFilter=Re,this.wrapR=Cn,this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1,this.layerUpdates=new Set}copy(t){return super.copy(t),this.wrapR=t.wrapR,this}addLayerUpdate(t){this.layerUpdates.add(t)}clearLayerUpdates(){this.layerUpdates.clear()}}class wo extends Ie{constructor(t=null,e=1,i=1,a=1){super(null),this.isData3DTexture=!0,this.image={data:t,width:e,height:i,depth:a},this.magFilter=Re,this.minFilter=Re,this.wrapR=Cn,this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1}copy(t){return super.copy(t),this.wrapR=t.wrapR,this}}const ia=class ia{constructor(t,e,i,a,r,o,l,h,d,p,T,u,f,x,w,m){this.elements=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],t!==void 0&&this.set(t,e,i,a,r,o,l,h,d,p,T,u,f,x,w,m)}set(t,e,i,a,r,o,l,h,d,p,T,u,f,x,w,m){const c=this.elements;return c[0]=t,c[4]=e,c[8]=i,c[12]=a,c[1]=r,c[5]=o,c[9]=l,c[13]=h,c[2]=d,c[6]=p,c[10]=T,c[14]=u,c[3]=f,c[7]=x,c[11]=w,c[15]=m,this}identity(){return this.set(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1),this}clone(){return new ia().fromArray(this.elements)}copy(t){const e=this.elements,i=t.elements;return e[0]=i[0],e[1]=i[1],e[2]=i[2],e[3]=i[3],e[4]=i[4],e[5]=i[5],e[6]=i[6],e[7]=i[7],e[8]=i[8],e[9]=i[9],e[10]=i[10],e[11]=i[11],e[12]=i[12],e[13]=i[13],e[14]=i[14],e[15]=i[15],this}copyPosition(t){const e=this.elements,i=t.elements;return e[12]=i[12],e[13]=i[13],e[14]=i[14],this}setFromMatrix3(t){const e=t.elements;return this.set(e[0],e[3],e[6],0,e[1],e[4],e[7],0,e[2],e[5],e[8],0,0,0,0,1),this}extractBasis(t,e,i){return this.determinantAffine()===0?(t.set(1,0,0),e.set(0,1,0),i.set(0,0,1),this):(t.setFromMatrixColumn(this,0),e.setFromMatrixColumn(this,1),i.setFromMatrixColumn(this,2),this)}makeBasis(t,e,i){return this.set(t.x,e.x,i.x,0,t.y,e.y,i.y,0,t.z,e.z,i.z,0,0,0,0,1),this}extractRotation(t){if(t.determinantAffine()===0)return this.identity();const e=this.elements,i=t.elements,a=1/fi.setFromMatrixColumn(t,0).length(),r=1/fi.setFromMatrixColumn(t,1).length(),o=1/fi.setFromMatrixColumn(t,2).length();return e[0]=i[0]*a,e[1]=i[1]*a,e[2]=i[2]*a,e[3]=0,e[4]=i[4]*r,e[5]=i[5]*r,e[6]=i[6]*r,e[7]=0,e[8]=i[8]*o,e[9]=i[9]*o,e[10]=i[10]*o,e[11]=0,e[12]=0,e[13]=0,e[14]=0,e[15]=1,this}makeRotationFromEuler(t){const e=this.elements,i=t.x,a=t.y,r=t.z,o=Math.cos(i),l=Math.sin(i),h=Math.cos(a),d=Math.sin(a),p=Math.cos(r),T=Math.sin(r);if(t.order==="XYZ"){const u=o*p,f=o*T,x=l*p,w=l*T;e[0]=h*p,e[4]=-h*T,e[8]=d,e[1]=f+x*d,e[5]=u-w*d,e[9]=-l*h,e[2]=w-u*d,e[6]=x+f*d,e[10]=o*h}else if(t.order==="YXZ"){const u=h*p,f=h*T,x=d*p,w=d*T;e[0]=u+w*l,e[4]=x*l-f,e[8]=o*d,e[1]=o*T,e[5]=o*p,e[9]=-l,e[2]=f*l-x,e[6]=w+u*l,e[10]=o*h}else if(t.order==="ZXY"){const u=h*p,f=h*T,x=d*p,w=d*T;e[0]=u-w*l,e[4]=-o*T,e[8]=x+f*l,e[1]=f+x*l,e[5]=o*p,e[9]=w-u*l,e[2]=-o*d,e[6]=l,e[10]=o*h}else if(t.order==="ZYX"){const u=o*p,f=o*T,x=l*p,w=l*T;e[0]=h*p,e[4]=x*d-f,e[8]=u*d+w,e[1]=h*T,e[5]=w*d+u,e[9]=f*d-x,e[2]=-d,e[6]=l*h,e[10]=o*h}else if(t.order==="YZX"){const u=o*h,f=o*d,x=l*h,w=l*d;e[0]=h*p,e[4]=w-u*T,e[8]=x*T+f,e[1]=T,e[5]=o*p,e[9]=-l*p,e[2]=-d*p,e[6]=f*T+x,e[10]=u-w*T}else if(t.order==="XZY"){const u=o*h,f=o*d,x=l*h,w=l*d;e[0]=h*p,e[4]=-T,e[8]=d*p,e[1]=u*T+w,e[5]=o*p,e[9]=f*T-x,e[2]=x*T-f,e[6]=l*p,e[10]=w*T+u}return e[3]=0,e[7]=0,e[11]=0,e[12]=0,e[13]=0,e[14]=0,e[15]=1,this}makeRotationFromQuaternion(t){return this.compose(yo,t,Mo)}lookAt(t,e,i){const a=this.elements;return We.subVectors(t,e),We.lengthSq()===0&&(We.z=1),We.normalize(),Nn.crossVectors(i,We),Nn.lengthSq()===0&&(Math.abs(i.z)===1?We.x+=1e-4:We.z+=1e-4,We.normalize(),Nn.crossVectors(i,We)),Nn.normalize(),us.crossVectors(We,Nn),a[0]=Nn.x,a[4]=us.x,a[8]=We.x,a[1]=Nn.y,a[5]=us.y,a[9]=We.y,a[2]=Nn.z,a[6]=us.z,a[10]=We.z,this}multiply(t){return this.multiplyMatrices(this,t)}premultiply(t){return this.multiplyMatrices(t,this)}multiplyMatrices(t,e){const i=t.elements,a=e.elements,r=this.elements,o=i[0],l=i[4],h=i[8],d=i[12],p=i[1],T=i[5],u=i[9],f=i[13],x=i[2],w=i[6],m=i[10],c=i[14],M=i[3],S=i[7],E=i[11],A=i[15],k=a[0],Q=a[4],y=a[8],I=a[12],R=a[1],H=a[5],P=a[9],z=a[13],L=a[2],G=a[6],q=a[10],O=a[14],rt=a[3],W=a[7],X=a[11],st=a[15];return r[0]=o*k+l*R+h*L+d*rt,r[4]=o*Q+l*H+h*G+d*W,r[8]=o*y+l*P+h*q+d*X,r[12]=o*I+l*z+h*O+d*st,r[1]=p*k+T*R+u*L+f*rt,r[5]=p*Q+T*H+u*G+f*W,r[9]=p*y+T*P+u*q+f*X,r[13]=p*I+T*z+u*O+f*st,r[2]=x*k+w*R+m*L+c*rt,r[6]=x*Q+w*H+m*G+c*W,r[10]=x*y+w*P+m*q+c*X,r[14]=x*I+w*z+m*O+c*st,r[3]=M*k+S*R+E*L+A*rt,r[7]=M*Q+S*H+E*G+A*W,r[11]=M*y+S*P+E*q+A*X,r[15]=M*I+S*z+E*O+A*st,this}multiplyScalar(t){const e=this.elements;return e[0]*=t,e[4]*=t,e[8]*=t,e[12]*=t,e[1]*=t,e[5]*=t,e[9]*=t,e[13]*=t,e[2]*=t,e[6]*=t,e[10]*=t,e[14]*=t,e[3]*=t,e[7]*=t,e[11]*=t,e[15]*=t,this}determinant(){const t=this.elements,e=t[0],i=t[4],a=t[8],r=t[12],o=t[1],l=t[5],h=t[9],d=t[13],p=t[2],T=t[6],u=t[10],f=t[14],x=t[3],w=t[7],m=t[11],c=t[15],M=h*f-d*u,S=l*f-d*T,E=l*u-h*T,A=o*f-d*p,k=o*u-h*p,Q=o*T-l*p;return e*(w*M-m*S+c*E)-i*(x*M-m*A+c*k)+a*(x*S-w*A+c*Q)-r*(x*E-w*k+m*Q)}determinantAffine(){const t=this.elements,e=t[0],i=t[4],a=t[8],r=t[1],o=t[5],l=t[9],h=t[2],d=t[6],p=t[10];return e*(o*p-l*d)-i*(r*p-l*h)+a*(r*d-o*h)}transpose(){const t=this.elements;let e;return e=t[1],t[1]=t[4],t[4]=e,e=t[2],t[2]=t[8],t[8]=e,e=t[6],t[6]=t[9],t[9]=e,e=t[3],t[3]=t[12],t[12]=e,e=t[7],t[7]=t[13],t[13]=e,e=t[11],t[11]=t[14],t[14]=e,this}setPosition(t,e,i){const a=this.elements;return t.isVector3?(a[12]=t.x,a[13]=t.y,a[14]=t.z):(a[12]=t,a[13]=e,a[14]=i),this}invert(){const t=this.elements,e=t[0],i=t[1],a=t[2],r=t[3],o=t[4],l=t[5],h=t[6],d=t[7],p=t[8],T=t[9],u=t[10],f=t[11],x=t[12],w=t[13],m=t[14],c=t[15],M=e*l-i*o,S=e*h-a*o,E=e*d-r*o,A=i*h-a*l,k=i*d-r*l,Q=a*d-r*h,y=p*w-T*x,I=p*m-u*x,R=p*c-f*x,H=T*m-u*w,P=T*c-f*w,z=u*c-f*m,L=M*z-S*P+E*H+A*R-k*I+Q*y;if(L===0)return this.set(0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0);const G=1/L;return t[0]=(l*z-h*P+d*H)*G,t[1]=(a*P-i*z-r*H)*G,t[2]=(w*Q-m*k+c*A)*G,t[3]=(u*k-T*Q-f*A)*G,t[4]=(h*R-o*z-d*I)*G,t[5]=(e*z-a*R+r*I)*G,t[6]=(m*E-x*Q-c*S)*G,t[7]=(p*Q-u*E+f*S)*G,t[8]=(o*P-l*R+d*y)*G,t[9]=(i*R-e*P-r*y)*G,t[10]=(x*k-w*E+c*M)*G,t[11]=(T*E-p*k-f*M)*G,t[12]=(l*I-o*H-h*y)*G,t[13]=(e*H-i*I+a*y)*G,t[14]=(w*S-x*A-m*M)*G,t[15]=(p*A-T*S+u*M)*G,this}scale(t){const e=this.elements,i=t.x,a=t.y,r=t.z;return e[0]*=i,e[4]*=a,e[8]*=r,e[1]*=i,e[5]*=a,e[9]*=r,e[2]*=i,e[6]*=a,e[10]*=r,e[3]*=i,e[7]*=a,e[11]*=r,this}getMaxScaleOnAxis(){const t=this.elements,e=t[0]*t[0]+t[1]*t[1]+t[2]*t[2],i=t[4]*t[4]+t[5]*t[5]+t[6]*t[6],a=t[8]*t[8]+t[9]*t[9]+t[10]*t[10];return Math.sqrt(Math.max(e,i,a))}makeTranslation(t,e,i){return t.isVector3?this.set(1,0,0,t.x,0,1,0,t.y,0,0,1,t.z,0,0,0,1):this.set(1,0,0,t,0,1,0,e,0,0,1,i,0,0,0,1),this}makeRotationX(t){const e=Math.cos(t),i=Math.sin(t);return this.set(1,0,0,0,0,e,-i,0,0,i,e,0,0,0,0,1),this}makeRotationY(t){const e=Math.cos(t),i=Math.sin(t);return this.set(e,0,i,0,0,1,0,0,-i,0,e,0,0,0,0,1),this}makeRotationZ(t){const e=Math.cos(t),i=Math.sin(t);return this.set(e,-i,0,0,i,e,0,0,0,0,1,0,0,0,0,1),this}makeRotationAxis(t,e){const i=Math.cos(e),a=Math.sin(e),r=1-i,o=t.x,l=t.y,h=t.z,d=r*o,p=r*l;return this.set(d*o+i,d*l-a*h,d*h+a*l,0,d*l+a*h,p*l+i,p*h-a*o,0,d*h-a*l,p*h+a*o,r*h*h+i,0,0,0,0,1),this}makeScale(t,e,i){return this.set(t,0,0,0,0,e,0,0,0,0,i,0,0,0,0,1),this}makeShear(t,e,i,a,r,o){return this.set(1,i,r,0,t,1,o,0,e,a,1,0,0,0,0,1),this}compose(t,e,i){const a=this.elements,r=e._x,o=e._y,l=e._z,h=e._w,d=r+r,p=o+o,T=l+l,u=r*d,f=r*p,x=r*T,w=o*p,m=o*T,c=l*T,M=h*d,S=h*p,E=h*T,A=i.x,k=i.y,Q=i.z;return a[0]=(1-(w+c))*A,a[1]=(f+E)*A,a[2]=(x-S)*A,a[3]=0,a[4]=(f-E)*k,a[5]=(1-(u+c))*k,a[6]=(m+M)*k,a[7]=0,a[8]=(x+S)*Q,a[9]=(m-M)*Q,a[10]=(1-(u+w))*Q,a[11]=0,a[12]=t.x,a[13]=t.y,a[14]=t.z,a[15]=1,this}decompose(t,e,i){const a=this.elements;t.x=a[12],t.y=a[13],t.z=a[14];const r=this.determinantAffine();if(r===0)return i.set(1,1,1),e.identity(),this;let o=fi.set(a[0],a[1],a[2]).length();const l=fi.set(a[4],a[5],a[6]).length(),h=fi.set(a[8],a[9],a[10]).length();r<0&&(o=-o),sn.copy(this);const d=1/o,p=1/l,T=1/h;return sn.elements[0]*=d,sn.elements[1]*=d,sn.elements[2]*=d,sn.elements[4]*=p,sn.elements[5]*=p,sn.elements[6]*=p,sn.elements[8]*=T,sn.elements[9]*=T,sn.elements[10]*=T,e.setFromRotationMatrix(sn),i.x=o,i.y=l,i.z=h,this}makePerspective(t,e,i,a,r,o,l=ln,h=!1){const d=this.elements,p=2*r/(e-t),T=2*r/(i-a),u=(e+t)/(e-t),f=(i+a)/(i-a);let x,w;if(h)x=r/(o-r),w=o*r/(o-r);else if(l===ln)x=-(o+r)/(o-r),w=-2*o*r/(o-r);else if(l===ns)x=-o/(o-r),w=-o*r/(o-r);else throw new Error("THREE.Matrix4.makePerspective(): Invalid coordinate system: "+l);return d[0]=p,d[4]=0,d[8]=u,d[12]=0,d[1]=0,d[5]=T,d[9]=f,d[13]=0,d[2]=0,d[6]=0,d[10]=x,d[14]=w,d[3]=0,d[7]=0,d[11]=-1,d[15]=0,this}makeOrthographic(t,e,i,a,r,o,l=ln,h=!1){const d=this.elements,p=2/(e-t),T=2/(i-a),u=-(e+t)/(e-t),f=-(i+a)/(i-a);let x,w;if(h)x=1/(o-r),w=o/(o-r);else if(l===ln)x=-2/(o-r),w=-(o+r)/(o-r);else if(l===ns)x=-1/(o-r),w=-r/(o-r);else throw new Error("THREE.Matrix4.makeOrthographic(): Invalid coordinate system: "+l);return d[0]=p,d[4]=0,d[8]=0,d[12]=u,d[1]=0,d[5]=T,d[9]=0,d[13]=f,d[2]=0,d[6]=0,d[10]=x,d[14]=w,d[3]=0,d[7]=0,d[11]=0,d[15]=1,this}equals(t){const e=this.elements,i=t.elements;for(let a=0;a<16;a++)if(e[a]!==i[a])return!1;return!0}fromArray(t,e=0){for(let i=0;i<16;i++)this.elements[i]=t[i+e];return this}toArray(t=[],e=0){const i=this.elements;return t[e]=i[0],t[e+1]=i[1],t[e+2]=i[2],t[e+3]=i[3],t[e+4]=i[4],t[e+5]=i[5],t[e+6]=i[6],t[e+7]=i[7],t[e+8]=i[8],t[e+9]=i[9],t[e+10]=i[10],t[e+11]=i[11],t[e+12]=i[12],t[e+13]=i[13],t[e+14]=i[14],t[e+15]=i[15],t}};ia.prototype.isMatrix4=!0;let pe=ia;const fi=new N,sn=new pe,yo=new N(0,0,0),Mo=new N(1,1,1),Nn=new N,us=new N,We=new N,v1=new pe,w1=new ui;class Kn{constructor(t=0,e=0,i=0,a=Kn.DEFAULT_ORDER){this.isEuler=!0,this._x=t,this._y=e,this._z=i,this._order=a}get x(){return this._x}set x(t){this._x=t,this._onChangeCallback()}get y(){return this._y}set y(t){this._y=t,this._onChangeCallback()}get z(){return this._z}set z(t){this._z=t,this._onChangeCallback()}get order(){return this._order}set order(t){this._order=t,this._onChangeCallback()}set(t,e,i,a=this._order){return this._x=t,this._y=e,this._z=i,this._order=a,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._order)}copy(t){return this._x=t._x,this._y=t._y,this._z=t._z,this._order=t._order,this._onChangeCallback(),this}setFromRotationMatrix(t,e=this._order,i=!0){const a=t.elements,r=a[0],o=a[4],l=a[8],h=a[1],d=a[5],p=a[9],T=a[2],u=a[6],f=a[10];switch(e){case"XYZ":this._y=Math.asin(ne(l,-1,1)),Math.abs(l)<.9999999?(this._x=Math.atan2(-p,f),this._z=Math.atan2(-o,r)):(this._x=Math.atan2(u,d),this._z=0);break;case"YXZ":this._x=Math.asin(-ne(p,-1,1)),Math.abs(p)<.9999999?(this._y=Math.atan2(l,f),this._z=Math.atan2(h,d)):(this._y=Math.atan2(-T,r),this._z=0);break;case"ZXY":this._x=Math.asin(ne(u,-1,1)),Math.abs(u)<.9999999?(this._y=Math.atan2(-T,f),this._z=Math.atan2(-o,d)):(this._y=0,this._z=Math.atan2(h,r));break;case"ZYX":this._y=Math.asin(-ne(T,-1,1)),Math.abs(T)<.9999999?(this._x=Math.atan2(u,f),this._z=Math.atan2(h,r)):(this._x=0,this._z=Math.atan2(-o,d));break;case"YZX":this._z=Math.asin(ne(h,-1,1)),Math.abs(h)<.9999999?(this._x=Math.atan2(-p,d),this._y=Math.atan2(-T,r)):(this._x=0,this._y=Math.atan2(l,f));break;case"XZY":this._z=Math.asin(-ne(o,-1,1)),Math.abs(o)<.9999999?(this._x=Math.atan2(u,d),this._y=Math.atan2(l,r)):(this._x=Math.atan2(-p,f),this._y=0);break;default:Ut("Euler: .setFromRotationMatrix() encountered an unknown order: "+e)}return this._order=e,i===!0&&this._onChangeCallback(),this}setFromQuaternion(t,e,i){return v1.makeRotationFromQuaternion(t),this.setFromRotationMatrix(v1,e,i)}setFromVector3(t,e=this._order){return this.set(t.x,t.y,t.z,e)}reorder(t){return w1.setFromEuler(this),this.setFromQuaternion(w1,t)}equals(t){return t._x===this._x&&t._y===this._y&&t._z===this._z&&t._order===this._order}fromArray(t){return this._x=t[0],this._y=t[1],this._z=t[2],t[3]!==void 0&&(this._order=t[3]),this._onChangeCallback(),this}toArray(t=[],e=0){return t[e]=this._x,t[e+1]=this._y,t[e+2]=this._z,t[e+3]=this._order,t}_onChange(t){return this._onChangeCallback=t,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._order}}Kn.DEFAULT_ORDER="XYZ";class Ur{constructor(){this.mask=1}set(t){this.mask=(1<<t|0)>>>0}enable(t){this.mask|=1<<t|0}enableAll(){this.mask=-1}toggle(t){this.mask^=1<<t|0}disable(t){this.mask&=~(1<<t|0)}disableAll(){this.mask=0}test(t){return(this.mask&t.mask)!==0}isEnabled(t){return(this.mask&(1<<t|0))!==0}}let Eo=0;const y1=new N,Ti=new ui,Mn=new pe,ps=new N,Bi=new N,bo=new N,ko=new ui,M1=new N(1,0,0),E1=new N(0,1,0),b1=new N(0,0,1),k1={type:"added"},So={type:"removed"},Qi={type:"childadded",child:null},Ea={type:"childremoved",child:null};class Ce extends hi{constructor(){super(),this.isObject3D=!0,Object.defineProperty(this,"id",{value:Eo++}),this.uuid=ci(),this.name="",this.type="Object3D",this.parent=null,this.children=[],this.up=Ce.DEFAULT_UP.clone();const t=new N,e=new Kn,i=new ui,a=new N(1,1,1);function r(){i.setFromEuler(e,!1)}function o(){e.setFromQuaternion(i,void 0,!1)}e._onChange(r),i._onChange(o),Object.defineProperties(this,{position:{configurable:!0,enumerable:!0,value:t},rotation:{configurable:!0,enumerable:!0,value:e},quaternion:{configurable:!0,enumerable:!0,value:i},scale:{configurable:!0,enumerable:!0,value:a},modelViewMatrix:{value:new pe},normalMatrix:{value:new Ot}}),this.matrix=new pe,this.matrixWorld=new pe,this.matrixAutoUpdate=Ce.DEFAULT_MATRIX_AUTO_UPDATE,this.matrixWorldAutoUpdate=Ce.DEFAULT_MATRIX_WORLD_AUTO_UPDATE,this.matrixWorldNeedsUpdate=!1,this.layers=new Ur,this.visible=!0,this.castShadow=!1,this.receiveShadow=!1,this.frustumCulled=!0,this.renderOrder=0,this.animations=[],this.customDepthMaterial=void 0,this.customDistanceMaterial=void 0,this.static=!1,this.userData={},this.pivot=null}onBeforeShadow(){}onAfterShadow(){}onBeforeRender(){}onAfterRender(){}applyMatrix4(t){this.matrixAutoUpdate&&this.updateMatrix(),this.matrix.premultiply(t),this.matrix.decompose(this.position,this.quaternion,this.scale),this.pivot!==null&&this.position.copy(this.pivot).applyMatrix4(this.matrix).sub(this.pivot)}applyQuaternion(t){return this.quaternion.premultiply(t),this}setRotationFromAxisAngle(t,e){this.quaternion.setFromAxisAngle(t,e)}setRotationFromEuler(t){this.quaternion.setFromEuler(t,!0)}setRotationFromMatrix(t){this.quaternion.setFromRotationMatrix(t)}setRotationFromQuaternion(t){this.quaternion.copy(t)}rotateOnAxis(t,e){return Ti.setFromAxisAngle(t,e),this.quaternion.multiply(Ti),this}rotateOnWorldAxis(t,e){return Ti.setFromAxisAngle(t,e),this.quaternion.premultiply(Ti),this}rotateX(t){return this.rotateOnAxis(M1,t)}rotateY(t){return this.rotateOnAxis(E1,t)}rotateZ(t){return this.rotateOnAxis(b1,t)}translateOnAxis(t,e){return y1.copy(t).applyQuaternion(this.quaternion),this.position.add(y1.multiplyScalar(e)),this}translateX(t){return this.translateOnAxis(M1,t)}translateY(t){return this.translateOnAxis(E1,t)}translateZ(t){return this.translateOnAxis(b1,t)}localToWorld(t){return this.updateWorldMatrix(!0,!1),t.applyMatrix4(this.matrixWorld)}worldToLocal(t){return this.updateWorldMatrix(!0,!1),t.applyMatrix4(Mn.copy(this.matrixWorld).invert())}lookAt(t,e,i){t.isVector3?ps.copy(t):ps.set(t,e,i);const a=this.parent;this.updateWorldMatrix(!0,!1),Bi.setFromMatrixPosition(this.matrixWorld),this.isCamera||this.isLight?Mn.lookAt(Bi,ps,this.up):Mn.lookAt(ps,Bi,this.up),this.quaternion.setFromRotationMatrix(Mn),a&&(Mn.extractRotation(a.matrixWorld),Ti.setFromRotationMatrix(Mn),this.quaternion.premultiply(Ti.invert()))}add(t){if(arguments.length>1){for(let e=0;e<arguments.length;e++)this.add(arguments[e]);return this}return t===this?(ae("Object3D.add: object can't be added as a child of itself.",t),this):(t&&t.isObject3D?(t.removeFromParent(),t.parent=this,this.children.push(t),t.dispatchEvent(k1),Qi.child=t,this.dispatchEvent(Qi),Qi.child=null):ae("Object3D.add: object not an instance of THREE.Object3D.",t),this)}remove(t){if(arguments.length>1){for(let i=0;i<arguments.length;i++)this.remove(arguments[i]);return this}const e=this.children.indexOf(t);return e!==-1&&(t.parent=null,this.children.splice(e,1),t.dispatchEvent(So),Ea.child=t,this.dispatchEvent(Ea),Ea.child=null),this}removeFromParent(){const t=this.parent;return t!==null&&t.remove(this),this}clear(){return this.remove(...this.children)}attach(t){return this.updateWorldMatrix(!0,!1),Mn.copy(this.matrixWorld).invert(),t.parent!==null&&(t.parent.updateWorldMatrix(!0,!1),Mn.multiply(t.parent.matrixWorld)),t.applyMatrix4(Mn),t.removeFromParent(),t.parent=this,this.children.push(t),t.updateWorldMatrix(!1,!0),t.dispatchEvent(k1),Qi.child=t,this.dispatchEvent(Qi),Qi.child=null,this}getObjectById(t){return this.getObjectByProperty("id",t)}getObjectByName(t){return this.getObjectByProperty("name",t)}getObjectByProperty(t,e){if(this[t]===e)return this;for(let i=0,a=this.children.length;i<a;i++){const o=this.children[i].getObjectByProperty(t,e);if(o!==void 0)return o}}getObjectsByProperty(t,e,i=[]){this[t]===e&&i.push(this);const a=this.children;for(let r=0,o=a.length;r<o;r++)a[r].getObjectsByProperty(t,e,i);return i}getWorldPosition(t){return this.updateWorldMatrix(!0,!1),t.setFromMatrixPosition(this.matrixWorld)}getWorldQuaternion(t){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(Bi,t,bo),t}getWorldScale(t){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(Bi,ko,t),t}getWorldDirection(t){this.updateWorldMatrix(!0,!1);const e=this.matrixWorld.elements;return t.set(e[8],e[9],e[10]).normalize()}raycast(){}intersectsFrustum(){return!0}traverse(t){t(this);const e=this.children;for(let i=0,a=e.length;i<a;i++)e[i].traverse(t)}traverseVisible(t){if(this.visible===!1)return;t(this);const e=this.children;for(let i=0,a=e.length;i<a;i++)e[i].traverseVisible(t)}traverseAncestors(t){const e=this.parent;e!==null&&(t(e),e.traverseAncestors(t))}updateMatrix(){this.matrix.compose(this.position,this.quaternion,this.scale);const t=this.pivot;if(t!==null){const e=t.x,i=t.y,a=t.z,r=this.matrix.elements;r[12]+=e-r[0]*e-r[4]*i-r[8]*a,r[13]+=i-r[1]*e-r[5]*i-r[9]*a,r[14]+=a-r[2]*e-r[6]*i-r[10]*a}this.matrixWorldNeedsUpdate=!0}updateMatrixWorld(t){this.matrixAutoUpdate&&this.updateMatrix(),(this.matrixWorldNeedsUpdate||t)&&(this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),this.matrixWorldNeedsUpdate=!1,t=!0);const e=this.children;for(let i=0,a=e.length;i<a;i++)e[i].updateMatrixWorld(t)}updateWorldMatrix(t,e,i=!1){const a=this.parent;if(t===!0&&a!==null&&a.updateWorldMatrix(!0,!1),this.matrixAutoUpdate&&this.updateMatrix(),(this.matrixWorldNeedsUpdate||i)&&(this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),this.matrixWorldNeedsUpdate=!1,i=!0),e===!0){const r=this.children;for(let o=0,l=r.length;o<l;o++)r[o].updateWorldMatrix(!1,!0,i)}}toJSON(t){const e=t===void 0||typeof t=="string",i={};e&&(t={geometries:{},materials:{},textures:{},images:{},shapes:{},skeletons:{},animations:{},nodes:{}},i.metadata={version:4.7,type:"Object",generator:"Object3D.toJSON"});const a={};a.uuid=this.uuid,a.type=this.type,a.name=this.name,a.castShadow=this.castShadow,a.receiveShadow=this.receiveShadow,a.visible=this.visible,a.frustumCulled=this.frustumCulled,a.renderOrder=this.renderOrder,a.static=this.static,a.matrixAutoUpdate=this.matrixAutoUpdate,Object.keys(this.userData).length>0&&(a.userData=this.userData),a.layers=this.layers.mask,a.matrix=this.matrix.toArray(),a.up=this.up.toArray(),this.pivot!==null&&(a.pivot=this.pivot.toArray()),this.morphTargetDictionary!==void 0&&(a.morphTargetDictionary=Object.assign({},this.morphTargetDictionary)),this.morphTargetInfluences!==void 0&&(a.morphTargetInfluences=this.morphTargetInfluences.slice()),this.isInstancedMesh&&(a.type="InstancedMesh",a.count=this.count,a.instanceMatrix=this.instanceMatrix.toJSON(),this.instanceColor!==null&&(a.instanceColor=this.instanceColor.toJSON())),this.isBatchedMesh&&(a.type="BatchedMesh",a.perObjectFrustumCulled=this.perObjectFrustumCulled,a.sortObjects=this.sortObjects,a.drawRanges=this._drawRanges,a.reservedRanges=this._reservedRanges,a.geometryInfo=this._geometryInfo.map(l=>({...l,boundingBox:l.boundingBox?l.boundingBox.toJSON():void 0,boundingSphere:l.boundingSphere?l.boundingSphere.toJSON():void 0})),a.instanceInfo=this._instanceInfo.map(l=>({...l})),a.availableInstanceIds=this._availableInstanceIds.slice(),a.availableGeometryIds=this._availableGeometryIds.slice(),a.nextIndexStart=this._nextIndexStart,a.nextVertexStart=this._nextVertexStart,a.geometryCount=this._geometryCount,a.maxInstanceCount=this._maxInstanceCount,a.maxVertexCount=this._maxVertexCount,a.maxIndexCount=this._maxIndexCount,a.geometryInitialized=this._geometryInitialized,a.matricesTexture=this._matricesTexture.toJSON(t),a.indirectTexture=this._indirectTexture.toJSON(t),this._colorsTexture!==null&&(a.colorsTexture=this._colorsTexture.toJSON(t)),this.boundingSphere!==null&&(a.boundingSphere=this.boundingSphere.toJSON()),this.boundingBox!==null&&(a.boundingBox=this.boundingBox.toJSON()));function r(l,h){return l[h.uuid]===void 0&&(l[h.uuid]=h.toJSON(t)),h.uuid}if(this.isScene)this.background&&(this.background.isColor?a.background=this.background.toJSON():this.background.isTexture&&(a.background=this.background.toJSON(t).uuid)),this.environment&&this.environment.isTexture&&this.environment.isRenderTargetTexture!==!0&&(a.environment=this.environment.toJSON(t).uuid);else if(this.isMesh||this.isLine||this.isPoints){a.geometry=r(t.geometries,this.geometry);const l=this.geometry.parameters;if(l!==void 0&&l.shapes!==void 0){const h=l.shapes;if(Array.isArray(h))for(let d=0,p=h.length;d<p;d++){const T=h[d];r(t.shapes,T)}else r(t.shapes,h)}}if(this.isSkinnedMesh&&(a.bindMode=this.bindMode,a.bindMatrix=this.bindMatrix.toArray(),this.skeleton!==void 0&&(r(t.skeletons,this.skeleton),a.skeleton=this.skeleton.uuid)),this.material!==void 0)if(Array.isArray(this.material)){const l=[];for(let h=0,d=this.material.length;h<d;h++)l.push(r(t.materials,this.material[h]));a.material=l}else a.material=r(t.materials,this.material);if(this.children.length>0){a.children=[];for(let l=0;l<this.children.length;l++)a.children.push(this.children[l].toJSON(t).object)}if(this.animations.length>0){a.animations=[];for(let l=0;l<this.animations.length;l++){const h=this.animations[l];a.animations.push(r(t.animations,h))}}if(e){const l=o(t.geometries),h=o(t.materials),d=o(t.textures),p=o(t.images),T=o(t.shapes),u=o(t.skeletons),f=o(t.animations),x=o(t.nodes);l.length>0&&(i.geometries=l),h.length>0&&(i.materials=h),d.length>0&&(i.textures=d),p.length>0&&(i.images=p),T.length>0&&(i.shapes=T),u.length>0&&(i.skeletons=u),f.length>0&&(i.animations=f),x.length>0&&(i.nodes=x)}return i.object=a,i;function o(l){const h=[];for(const d in l){const p=l[d];delete p.metadata,h.push(p)}return h}}clone(t){return new this.constructor().copy(this,t)}copy(t,e=!0){if(this.name=t.name,this.up.copy(t.up),this.position.copy(t.position),this.rotation.order=t.rotation.order,this.quaternion.copy(t.quaternion),this.scale.copy(t.scale),this.pivot=t.pivot!==null?t.pivot.clone():null,this.matrix.copy(t.matrix),this.matrixWorld.copy(t.matrixWorld),this.matrixAutoUpdate=t.matrixAutoUpdate,this.matrixWorldAutoUpdate=t.matrixWorldAutoUpdate,this.matrixWorldNeedsUpdate=t.matrixWorldNeedsUpdate,this.layers.mask=t.layers.mask,this.visible=t.visible,this.castShadow=t.castShadow,this.receiveShadow=t.receiveShadow,this.frustumCulled=t.frustumCulled,this.renderOrder=t.renderOrder,this.static=t.static,this.animations=t.animations.slice(),this.userData=JSON.parse(JSON.stringify(t.userData)),e===!0)for(let i=0;i<t.children.length;i++){const a=t.children[i];this.add(a.clone())}return this}dispose(){this.dispatchEvent({type:"dispose"})}}Ce.DEFAULT_UP=new N(0,1,0);Ce.DEFAULT_MATRIX_AUTO_UPDATE=!0;Ce.DEFAULT_MATRIX_WORLD_AUTO_UPDATE=!0;class ri extends Ce{constructor(){super(),this.isGroup=!0,this.type="Group"}}const Ao={type:"move"};class ba{constructor(){this._targetRay=null,this._grip=null,this._hand=null}getHandSpace(){return this._hand===null&&(this._hand=new ri,this._hand.matrixAutoUpdate=!1,this._hand.visible=!1,this._hand.joints={},this._hand.inputState={pinching:!1}),this._hand}getTargetRaySpace(){return this._targetRay===null&&(this._targetRay=new ri,this._targetRay.matrixAutoUpdate=!1,this._targetRay.visible=!1,this._targetRay.hasLinearVelocity=!1,this._targetRay.linearVelocity=new N,this._targetRay.hasAngularVelocity=!1,this._targetRay.angularVelocity=new N),this._targetRay}getGripSpace(){return this._grip===null&&(this._grip=new ri,this._grip.matrixAutoUpdate=!1,this._grip.visible=!1,this._grip.hasLinearVelocity=!1,this._grip.linearVelocity=new N,this._grip.hasAngularVelocity=!1,this._grip.angularVelocity=new N,this._grip.eventsEnabled=!1),this._grip}dispatchEvent(t){return this._targetRay!==null&&this._targetRay.dispatchEvent(t),this._grip!==null&&this._grip.dispatchEvent(t),this._hand!==null&&this._hand.dispatchEvent(t),this}connect(t){if(t&&t.hand){const e=this._hand;if(e)for(const i of t.hand.values())this._getHandJoint(e,i)}return this.dispatchEvent({type:"connected",data:t}),this}disconnect(t){return this.dispatchEvent({type:"disconnected",data:t}),this._targetRay!==null&&(this._targetRay.visible=!1),this._grip!==null&&(this._grip.visible=!1),this._hand!==null&&(this._hand.visible=!1),this}update(t,e,i){let a=null,r=null,o=null;const l=this._targetRay,h=this._grip,d=this._hand;if(t&&e.session.visibilityState!=="visible-blurred"){if(d&&t.hand){o=!0;for(const w of t.hand.values()){const m=e.getJointPose(w,i),c=this._getHandJoint(d,w);m!==null&&(c.matrix.fromArray(m.transform.matrix),c.matrix.decompose(c.position,c.quaternion,c.scale),c.matrixWorldNeedsUpdate=!0,c.jointRadius=m.radius),c.visible=m!==null}const p=d.joints["index-finger-tip"],T=d.joints["thumb-tip"],u=p.position.distanceTo(T.position),f=.02,x=.005;d.inputState.pinching&&u>f+x?(d.inputState.pinching=!1,this.dispatchEvent({type:"pinchend",handedness:t.handedness,target:this})):!d.inputState.pinching&&u<=f-x&&(d.inputState.pinching=!0,this.dispatchEvent({type:"pinchstart",handedness:t.handedness,target:this}))}else h!==null&&t.gripSpace&&(r=e.getPose(t.gripSpace,i),r!==null&&(h.matrix.fromArray(r.transform.matrix),h.matrix.decompose(h.position,h.quaternion,h.scale),h.matrixWorldNeedsUpdate=!0,r.linearVelocity?(h.hasLinearVelocity=!0,h.linearVelocity.copy(r.linearVelocity)):h.hasLinearVelocity=!1,r.angularVelocity?(h.hasAngularVelocity=!0,h.angularVelocity.copy(r.angularVelocity)):h.hasAngularVelocity=!1,h.eventsEnabled&&h.dispatchEvent({type:"gripUpdated",data:t,target:this})));l!==null&&(a=e.getPose(t.targetRaySpace,i),a===null&&r!==null&&(a=r),a!==null&&(l.matrix.fromArray(a.transform.matrix),l.matrix.decompose(l.position,l.quaternion,l.scale),l.matrixWorldNeedsUpdate=!0,a.linearVelocity?(l.hasLinearVelocity=!0,l.linearVelocity.copy(a.linearVelocity)):l.hasLinearVelocity=!1,a.angularVelocity?(l.hasAngularVelocity=!0,l.angularVelocity.copy(a.angularVelocity)):l.hasAngularVelocity=!1,this.dispatchEvent(Ao)))}return l!==null&&(l.visible=a!==null),h!==null&&(h.visible=r!==null),d!==null&&(d.visible=o!==null),this}_getHandJoint(t,e){if(t.joints[e.jointName]===void 0){const i=new ri;i.matrixAutoUpdate=!1,i.visible=!1,t.joints[e.jointName]=i,t.add(i)}return t.joints[e.jointName]}}const Br={aliceblue:15792383,antiquewhite:16444375,aqua:65535,aquamarine:8388564,azure:15794175,beige:16119260,bisque:16770244,black:0,blanchedalmond:16772045,blue:255,blueviolet:9055202,brown:10824234,burlywood:14596231,cadetblue:6266528,chartreuse:8388352,chocolate:13789470,coral:16744272,cornflowerblue:6591981,cornsilk:16775388,crimson:14423100,cyan:65535,darkblue:139,darkcyan:35723,darkgoldenrod:12092939,darkgray:11119017,darkgreen:25600,darkgrey:11119017,darkkhaki:12433259,darkmagenta:9109643,darkolivegreen:5597999,darkorange:16747520,darkorchid:10040012,darkred:9109504,darksalmon:15308410,darkseagreen:9419919,darkslateblue:4734347,darkslategray:3100495,darkslategrey:3100495,darkturquoise:52945,darkviolet:9699539,deeppink:16716947,deepskyblue:49151,dimgray:6908265,dimgrey:6908265,dodgerblue:2003199,firebrick:11674146,floralwhite:16775920,forestgreen:2263842,fuchsia:16711935,gainsboro:14474460,ghostwhite:16316671,gold:16766720,goldenrod:14329120,gray:8421504,green:32768,greenyellow:11403055,grey:8421504,honeydew:15794160,hotpink:16738740,indianred:13458524,indigo:4915330,ivory:16777200,khaki:15787660,lavender:15132410,lavenderblush:16773365,lawngreen:8190976,lemonchiffon:16775885,lightblue:11393254,lightcoral:15761536,lightcyan:14745599,lightgoldenrodyellow:16448210,lightgray:13882323,lightgreen:9498256,lightgrey:13882323,lightpink:16758465,lightsalmon:16752762,lightseagreen:2142890,lightskyblue:8900346,lightslategray:7833753,lightslategrey:7833753,lightsteelblue:11584734,lightyellow:16777184,lime:65280,limegreen:3329330,linen:16445670,magenta:16711935,maroon:8388608,mediumaquamarine:6737322,mediumblue:205,mediumorchid:12211667,mediumpurple:9662683,mediumseagreen:3978097,mediumslateblue:8087790,mediumspringgreen:64154,mediumturquoise:4772300,mediumvioletred:13047173,midnightblue:1644912,mintcream:16121850,mistyrose:16770273,moccasin:16770229,navajowhite:16768685,navy:128,oldlace:16643558,olive:8421376,olivedrab:7048739,orange:16753920,orangered:16729344,orchid:14315734,palegoldenrod:15657130,palegreen:10025880,paleturquoise:11529966,palevioletred:14381203,papayawhip:16773077,peachpuff:16767673,peru:13468991,pink:16761035,plum:14524637,powderblue:11591910,purple:8388736,rebeccapurple:6697881,red:16711680,rosybrown:12357519,royalblue:4286945,saddlebrown:9127187,salmon:16416882,sandybrown:16032864,seagreen:3050327,seashell:16774638,sienna:10506797,silver:12632256,skyblue:8900331,slateblue:6970061,slategray:7372944,slategrey:7372944,snow:16775930,springgreen:65407,steelblue:4620980,tan:13808780,teal:32896,thistle:14204888,tomato:16737095,turquoise:4251856,violet:15631086,wheat:16113331,white:16777215,whitesmoke:16119285,yellow:16776960,yellowgreen:10145074},Vn={h:0,s:0,l:0},ms={h:0,s:0,l:0};function ka(s,t,e){return e<0&&(e+=1),e>1&&(e-=1),e<1/6?s+(t-s)*6*e:e<1/2?t:e<2/3?s+(t-s)*6*(2/3-e):s}class $t{constructor(t,e,i){return this.isColor=!0,this.r=1,this.g=1,this.b=1,this.set(t,e,i)}set(t,e,i){if(e===void 0&&i===void 0){const a=t;a&&a.isColor?this.copy(a):typeof a=="number"?this.setHex(a):typeof a=="string"&&this.setStyle(a)}else this.setRGB(t,e,i);return this}setScalar(t){return this.r=t,this.g=t,this.b=t,this}setHex(t,e=tn){return t=Math.floor(t),this.r=(t>>16&255)/255,this.g=(t>>8&255)/255,this.b=(t&255)/255,ee.colorSpaceToWorking(this,e),this}setRGB(t,e,i,a=ee.workingColorSpace){return this.r=t,this.g=e,this.b=i,ee.colorSpaceToWorking(this,a),this}setHSL(t,e,i,a=ee.workingColorSpace){if(t=fo(t,1),e=ne(e,0,1),i=ne(i,0,1),e===0)this.r=this.g=this.b=i;else{const r=i<=.5?i*(1+e):i+e-i*e,o=2*i-r;this.r=ka(o,r,t+1/3),this.g=ka(o,r,t),this.b=ka(o,r,t-1/3)}return ee.colorSpaceToWorking(this,a),this}setStyle(t,e=tn){function i(r){r!==void 0&&parseFloat(r)<1&&Ut("Color: Alpha component of "+t+" will be ignored.")}let a;if(a=/^(\w+)\(([^\)]*)\)/.exec(t)){let r;const o=a[1],l=a[2];switch(o){case"rgb":case"rgba":if(r=/^\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*(\d+(?:\.\d+)?|\.\d+)\s*)?$/.exec(l))return i(r[4]),this.setRGB(Math.min(255,parseInt(r[1],10))/255,Math.min(255,parseInt(r[2],10))/255,Math.min(255,parseInt(r[3],10))/255,e);if(r=/^\s*(\d+(?:\.\d+)?|\.\d+)\%\s*,\s*(\d+(?:\.\d+)?|\.\d+)\%\s*,\s*(\d+(?:\.\d+)?|\.\d+)\%\s*(?:,\s*(\d+(?:\.\d+)?|\.\d+)\s*)?$/.exec(l))return i(r[4]),this.setRGB(Math.min(100,parseFloat(r[1]))/100,Math.min(100,parseFloat(r[2]))/100,Math.min(100,parseFloat(r[3]))/100,e);break;case"hsl":case"hsla":if(r=/^\s*([+-]?(?:\d+(?:\.\d+)?|\.\d+))\s*,\s*(\d+(?:\.\d+)?|\.\d+)\%\s*,\s*(\d+(?:\.\d+)?|\.\d+)\%\s*(?:,\s*(\d+(?:\.\d+)?|\.\d+)\s*)?$/.exec(l))return i(r[4]),this.setHSL(parseFloat(r[1])/360,parseFloat(r[2])/100,parseFloat(r[3])/100,e);break;default:Ut("Color: Unknown color model "+t)}}else if(a=/^\#([A-Fa-f\d]+)$/.exec(t)){const r=a[1],o=r.length;if(o===3)return this.setRGB(parseInt(r.charAt(0),16)/15,parseInt(r.charAt(1),16)/15,parseInt(r.charAt(2),16)/15,e);if(o===6)return this.setHex(parseInt(r,16),e);Ut("Color: Invalid hex color "+t)}else if(t&&t.length>0)return this.setColorName(t,e);return this}setColorName(t,e=tn){const i=Br[t.toLowerCase()];return i!==void 0?this.setHex(i,e):Ut("Color: Unknown color "+t),this}clone(){return new this.constructor(this.r,this.g,this.b)}copy(t){return this.r=t.r,this.g=t.g,this.b=t.b,this}copySRGBToLinear(t){return this.r=Rn(t.r),this.g=Rn(t.g),this.b=Rn(t.b),this}copyLinearToSRGB(t){return this.r=Ri(t.r),this.g=Ri(t.g),this.b=Ri(t.b),this}convertSRGBToLinear(){return this.copySRGBToLinear(this),this}convertLinearToSRGB(){return this.copyLinearToSRGB(this),this}getHex(t=tn){return ee.workingToColorSpace(Pe.copy(this),t),Math.round(ne(Pe.r*255,0,255))*65536+Math.round(ne(Pe.g*255,0,255))*256+Math.round(ne(Pe.b*255,0,255))}getHexString(t=tn){return("000000"+this.getHex(t).toString(16)).slice(-6)}getHSL(t,e=ee.workingColorSpace){ee.workingToColorSpace(Pe.copy(this),e);const i=Pe.r,a=Pe.g,r=Pe.b,o=Math.max(i,a,r),l=Math.min(i,a,r);let h,d;const p=(l+o)/2;if(l===o)h=0,d=0;else{const T=o-l;switch(d=p<=.5?T/(o+l):T/(2-o-l),o){case i:h=(a-r)/T+(a<r?6:0);break;case a:h=(r-i)/T+2;break;case r:h=(i-a)/T+4;break}h/=6}return t.h=h,t.s=d,t.l=p,t}getRGB(t,e=ee.workingColorSpace){return ee.workingToColorSpace(Pe.copy(this),e),t.r=Pe.r,t.g=Pe.g,t.b=Pe.b,t}getStyle(t=tn){ee.workingToColorSpace(Pe.copy(this),t);const e=Pe.r,i=Pe.g,a=Pe.b;return t!==tn?`color(${t} ${e.toFixed(3)} ${i.toFixed(3)} ${a.toFixed(3)})`:`rgb(${Math.round(e*255)},${Math.round(i*255)},${Math.round(a*255)})`}offsetHSL(t,e,i){return this.getHSL(Vn),this.setHSL(Vn.h+t,Vn.s+e,Vn.l+i)}add(t){return this.r+=t.r,this.g+=t.g,this.b+=t.b,this}addColors(t,e){return this.r=t.r+e.r,this.g=t.g+e.g,this.b=t.b+e.b,this}addScalar(t){return this.r+=t,this.g+=t,this.b+=t,this}sub(t){return this.r=Math.max(0,this.r-t.r),this.g=Math.max(0,this.g-t.g),this.b=Math.max(0,this.b-t.b),this}multiply(t){return this.r*=t.r,this.g*=t.g,this.b*=t.b,this}multiplyScalar(t){return this.r*=t,this.g*=t,this.b*=t,this}lerp(t,e){return this.r+=(t.r-this.r)*e,this.g+=(t.g-this.g)*e,this.b+=(t.b-this.b)*e,this}lerpColors(t,e,i){return this.r=t.r+(e.r-t.r)*i,this.g=t.g+(e.g-t.g)*i,this.b=t.b+(e.b-t.b)*i,this}lerpHSL(t,e){this.getHSL(Vn),t.getHSL(ms);const i=_a(Vn.h,ms.h,e),a=_a(Vn.s,ms.s,e),r=_a(Vn.l,ms.l,e);return this.setHSL(i,a,r),this}setFromVector3(t){return this.r=t.x,this.g=t.y,this.b=t.z,this}applyMatrix3(t){const e=this.r,i=this.g,a=this.b,r=t.elements;return this.r=r[0]*e+r[3]*i+r[6]*a,this.g=r[1]*e+r[4]*i+r[7]*a,this.b=r[2]*e+r[5]*i+r[8]*a,this}equals(t){return t.r===this.r&&t.g===this.g&&t.b===this.b}fromArray(t,e=0){return this.r=t[e],this.g=t[e+1],this.b=t[e+2],this}toArray(t=[],e=0){return t[e]=this.r,t[e+1]=this.g,t[e+2]=this.b,t}fromBufferAttribute(t,e){return this.r=t.getX(e),this.g=t.getY(e),this.b=t.getZ(e),this}toJSON(){return this.getHex()}*[Symbol.iterator](){yield this.r,yield this.g,yield this.b}}const Pe=new $t;$t.NAMES=Br;class Co extends Ce{constructor(){super(),this.isScene=!0,this.type="Scene",this.background=null,this.environment=null,this.fog=null,this.backgroundBlurriness=0,this.backgroundIntensity=1,this.backgroundRotation=new Kn,this.environmentIntensity=1,this.environmentRotation=new Kn,this.overrideMaterial=null,typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("observe",{detail:this}))}copy(t,e){return super.copy(t,e),this.background=t.background!==null?t.background.clone():null,this.environment=t.environment!==null?t.environment.clone():null,this.fog=t.fog!==null?t.fog.clone():null,this.backgroundBlurriness=t.backgroundBlurriness,this.backgroundIntensity=t.backgroundIntensity,this.backgroundRotation.copy(t.backgroundRotation),this.environmentIntensity=t.environmentIntensity,this.environmentRotation.copy(t.environmentRotation),this.overrideMaterial=t.overrideMaterial!==null?t.overrideMaterial.clone():null,this.matrixAutoUpdate=t.matrixAutoUpdate,this}toJSON(t){const e=super.toJSON(t);return this.fog!==null&&(e.object.fog=this.fog.toJSON()),e.object.backgroundBlurriness=this.backgroundBlurriness,e.object.backgroundIntensity=this.backgroundIntensity,e.object.backgroundRotation=this.backgroundRotation.toArray(),e.object.environmentIntensity=this.environmentIntensity,e.object.environmentRotation=this.environmentRotation.toArray(),e}}const an=new N,En=new N,Sa=new N,bn=new N,gi=new N,xi=new N,S1=new N,Aa=new N,Ca=new N,La=new N,Ra=new Qe,Da=new Qe,Ha=new Qe;class en{constructor(t=new N,e=new N,i=new N){this.a=t,this.b=e,this.c=i}static getNormal(t,e,i,a){a.subVectors(i,e),an.subVectors(t,e),a.cross(an);const r=a.lengthSq();return r>0?a.multiplyScalar(1/Math.sqrt(r)):a.set(0,0,0)}static getBarycoord(t,e,i,a,r){an.subVectors(a,e),En.subVectors(i,e),Sa.subVectors(t,e);const o=an.dot(an),l=an.dot(En),h=an.dot(Sa),d=En.dot(En),p=En.dot(Sa),T=o*d-l*l;if(T===0)return r.set(0,0,0),null;const u=1/T,f=(d*h-l*p)*u,x=(o*p-l*h)*u;return r.set(1-f-x,x,f)}static containsPoint(t,e,i,a){return this.getBarycoord(t,e,i,a,bn)===null?!1:bn.x>=0&&bn.y>=0&&bn.x+bn.y<=1}static getInterpolation(t,e,i,a,r,o,l,h){return this.getBarycoord(t,e,i,a,bn)===null?(h.x=0,h.y=0,"z"in h&&(h.z=0),"w"in h&&(h.w=0),null):(h.setScalar(0),h.addScaledVector(r,bn.x),h.addScaledVector(o,bn.y),h.addScaledVector(l,bn.z),h)}static getInterpolatedAttribute(t,e,i,a,r,o){return Ra.setScalar(0),Da.setScalar(0),Ha.setScalar(0),Ra.fromBufferAttribute(t,e),Da.fromBufferAttribute(t,i),Ha.fromBufferAttribute(t,a),o.setScalar(0),o.addScaledVector(Ra,r.x),o.addScaledVector(Da,r.y),o.addScaledVector(Ha,r.z),o}static isFrontFacing(t,e,i,a){return an.subVectors(i,e),En.subVectors(t,e),an.cross(En).dot(a)<0}set(t,e,i){return this.a.copy(t),this.b.copy(e),this.c.copy(i),this}setFromPointsAndIndices(t,e,i,a){return this.a.copy(t[e]),this.b.copy(t[i]),this.c.copy(t[a]),this}setFromAttributeAndIndices(t,e,i,a){return this.a.fromBufferAttribute(t,e),this.b.fromBufferAttribute(t,i),this.c.fromBufferAttribute(t,a),this}clone(){return new this.constructor().copy(this)}copy(t){return this.a.copy(t.a),this.b.copy(t.b),this.c.copy(t.c),this}getArea(){return an.subVectors(this.c,this.b),En.subVectors(this.a,this.b),an.cross(En).length()*.5}getMidpoint(t){return t.addVectors(this.a,this.b).add(this.c).multiplyScalar(1/3)}getNormal(t){return en.getNormal(this.a,this.b,this.c,t)}getPlane(t){return t.setFromCoplanarPoints(this.a,this.b,this.c)}getBarycoord(t,e){return en.getBarycoord(t,this.a,this.b,this.c,e)}getInterpolation(t,e,i,a,r){return en.getInterpolation(t,this.a,this.b,this.c,e,i,a,r)}containsPoint(t){return en.containsPoint(t,this.a,this.b,this.c)}isFrontFacing(t){return en.isFrontFacing(this.a,this.b,this.c,t)}intersectsBox(t){return t.intersectsTriangle(this)}closestPointToPoint(t,e){const i=this.a,a=this.b,r=this.c;let o,l;gi.subVectors(a,i),xi.subVectors(r,i),Aa.subVectors(t,i);const h=gi.dot(Aa),d=xi.dot(Aa);if(h<=0&&d<=0)return e.copy(i);Ca.subVectors(t,a);const p=gi.dot(Ca),T=xi.dot(Ca);if(p>=0&&T<=p)return e.copy(a);const u=h*T-p*d;if(u<=0&&h>=0&&p<=0&&h-p>0)return o=h/(h-p),e.copy(i).addScaledVector(gi,o);La.subVectors(t,r);const f=gi.dot(La),x=xi.dot(La);if(x>=0&&f<=x)return e.copy(r);const w=f*d-h*x;if(w<=0&&d>=0&&x<=0)return l=d/(d-x),e.copy(i).addScaledVector(xi,l);const m=p*x-f*T;if(m<=0&&T-p>=0&&f-x>=0)return S1.subVectors(r,a),l=(T-p)/(T-p+(f-x)),e.copy(a).addScaledVector(S1,l);const c=1/(m+w+u);return o=w*c,l=u*c,e.copy(i).addScaledVector(gi,o).addScaledVector(xi,l)}equals(t){return t.a.equals(this.a)&&t.b.equals(this.b)&&t.c.equals(this.c)}}class ss{constructor(t=new N(1/0,1/0,1/0),e=new N(-1/0,-1/0,-1/0)){this.isBox3=!0,this.min=t,this.max=e}set(t,e){return this.min.copy(t),this.max.copy(e),this}setFromArray(t){this.makeEmpty();for(let e=0,i=t.length;e<i;e+=3)this.expandByPoint(rn.fromArray(t,e));return this}setFromBufferAttribute(t){this.makeEmpty();for(let e=0,i=t.count;e<i;e++)this.expandByPoint(rn.fromBufferAttribute(t,e));return this}setFromPoints(t){this.makeEmpty();for(let e=0,i=t.length;e<i;e++)this.expandByPoint(t[e]);return this}setFromCenterAndSize(t,e){const i=rn.copy(e).multiplyScalar(.5);return this.min.copy(t).sub(i),this.max.copy(t).add(i),this}setFromObject(t,e=!1){return this.makeEmpty(),this.expandByObject(t,e)}clone(){return new this.constructor().copy(this)}copy(t){return this.min.copy(t.min),this.max.copy(t.max),this}makeEmpty(){return this.min.x=this.min.y=this.min.z=1/0,this.max.x=this.max.y=this.max.z=-1/0,this}isEmpty(){return this.max.x<this.min.x||this.max.y<this.min.y||this.max.z<this.min.z}getCenter(t){return this.isEmpty()?t.set(0,0,0):t.addVectors(this.min,this.max).multiplyScalar(.5)}getSize(t){return this.isEmpty()?t.set(0,0,0):t.subVectors(this.max,this.min)}expandByPoint(t){return this.min.min(t),this.max.max(t),this}expandByVector(t){return this.min.sub(t),this.max.add(t),this}expandByScalar(t){return this.min.addScalar(-t),this.max.addScalar(t),this}expandByObject(t,e=!1){t.updateWorldMatrix(!1,!1);const i=t.geometry;if(i!==void 0){const r=i.getAttribute("position");if(e===!0&&r!==void 0&&t.isInstancedMesh!==!0&&t.isBatchedMesh!==!0)for(let o=0,l=r.count;o<l;o++)t.isMesh===!0?t.getVertexPosition(o,rn):rn.fromBufferAttribute(r,o),rn.applyMatrix4(t.matrixWorld),this.expandByPoint(rn);else t.boundingBox!==void 0?(t.boundingBox===null&&t.computeBoundingBox(),fs.copy(t.boundingBox)):(i.boundingBox===null&&i.computeBoundingBox(),fs.copy(i.boundingBox)),fs.applyMatrix4(t.matrixWorld),this.union(fs)}const a=t.children;for(let r=0,o=a.length;r<o;r++)this.expandByObject(a[r],e);return this}containsPoint(t){return t.x>=this.min.x&&t.x<=this.max.x&&t.y>=this.min.y&&t.y<=this.max.y&&t.z>=this.min.z&&t.z<=this.max.z}containsBox(t){return this.min.x<=t.min.x&&t.max.x<=this.max.x&&this.min.y<=t.min.y&&t.max.y<=this.max.y&&this.min.z<=t.min.z&&t.max.z<=this.max.z}getParameter(t,e){return e.set((t.x-this.min.x)/(this.max.x-this.min.x),(t.y-this.min.y)/(this.max.y-this.min.y),(t.z-this.min.z)/(this.max.z-this.min.z))}intersectsBox(t){return t.max.x>=this.min.x&&t.min.x<=this.max.x&&t.max.y>=this.min.y&&t.min.y<=this.max.y&&t.max.z>=this.min.z&&t.min.z<=this.max.z}intersectsSphere(t){return this.clampPoint(t.center,rn),rn.distanceToSquared(t.center)<=t.radius*t.radius}intersectsPlane(t){let e,i;return t.normal.x>0?(e=t.normal.x*this.min.x,i=t.normal.x*this.max.x):(e=t.normal.x*this.max.x,i=t.normal.x*this.min.x),t.normal.y>0?(e+=t.normal.y*this.min.y,i+=t.normal.y*this.max.y):(e+=t.normal.y*this.max.y,i+=t.normal.y*this.min.y),t.normal.z>0?(e+=t.normal.z*this.min.z,i+=t.normal.z*this.max.z):(e+=t.normal.z*this.max.z,i+=t.normal.z*this.min.z),e<=-t.constant&&i>=-t.constant}intersectsTriangle(t){if(this.isEmpty())return!1;this.getCenter(Oi),Ts.subVectors(this.max,Oi),_i.subVectors(t.a,Oi),vi.subVectors(t.b,Oi),wi.subVectors(t.c,Oi),Un.subVectors(vi,_i),Bn.subVectors(wi,vi),ni.subVectors(_i,wi);let e=[0,-Un.z,Un.y,0,-Bn.z,Bn.y,0,-ni.z,ni.y,Un.z,0,-Un.x,Bn.z,0,-Bn.x,ni.z,0,-ni.x,-Un.y,Un.x,0,-Bn.y,Bn.x,0,-ni.y,ni.x,0];return!Fa(e,_i,vi,wi,Ts)||(e=[1,0,0,0,1,0,0,0,1],!Fa(e,_i,vi,wi,Ts))?!1:(Qs.crossVectors(Un,Bn),e=[Qs.x,Qs.y,Qs.z],Fa(e,_i,vi,wi,Ts))}clampPoint(t,e){return e.copy(t).clamp(this.min,this.max)}distanceToPoint(t){return this.clampPoint(t,rn).distanceTo(t)}getBoundingSphere(t){return this.isEmpty()?t.makeEmpty():(this.getCenter(t.center),t.radius=this.getSize(rn).length()*.5),t}intersect(t){return this.min.max(t.min),this.max.min(t.max),this.isEmpty()&&this.makeEmpty(),this}union(t){return this.min.min(t.min),this.max.max(t.max),this}applyMatrix4(t){return this.isEmpty()?this:(kn[0].set(this.min.x,this.min.y,this.min.z).applyMatrix4(t),kn[1].set(this.min.x,this.min.y,this.max.z).applyMatrix4(t),kn[2].set(this.min.x,this.max.y,this.min.z).applyMatrix4(t),kn[3].set(this.min.x,this.max.y,this.max.z).applyMatrix4(t),kn[4].set(this.max.x,this.min.y,this.min.z).applyMatrix4(t),kn[5].set(this.max.x,this.min.y,this.max.z).applyMatrix4(t),kn[6].set(this.max.x,this.max.y,this.min.z).applyMatrix4(t),kn[7].set(this.max.x,this.max.y,this.max.z).applyMatrix4(t),this.setFromPoints(kn),this)}translate(t){return this.min.add(t),this.max.add(t),this}equals(t){return t.min.equals(this.min)&&t.max.equals(this.max)}toJSON(){return{min:this.min.toArray(),max:this.max.toArray()}}fromJSON(t){return this.min.fromArray(t.min),this.max.fromArray(t.max),this}}const kn=[new N,new N,new N,new N,new N,new N,new N,new N],rn=new N,fs=new ss,_i=new N,vi=new N,wi=new N,Un=new N,Bn=new N,ni=new N,Oi=new N,Ts=new N,Qs=new N,ii=new N;function Fa(s,t,e,i,a){for(let r=0,o=s.length-3;r<=o;r+=3){ii.fromArray(s,r);const l=a.x*Math.abs(ii.x)+a.y*Math.abs(ii.y)+a.z*Math.abs(ii.z),h=t.dot(ii),d=e.dot(ii),p=i.dot(ii);if(Math.max(-Math.max(h,d,p),Math.min(h,d,p))>l)return!1}return!0}const ve=new N,gs=new Wt;let Lo=0;class _n extends hi{constructor(t,e,i=!1){if(super(),Array.isArray(t))throw new TypeError("THREE.BufferAttribute: array should be a Typed Array.");this.isBufferAttribute=!0,Object.defineProperty(this,"id",{value:Lo++}),this.name="",this.array=t,this.itemSize=e,this.count=t!==void 0?t.length/e:0,this.normalized=i,this.usage=Fr,this.updateRanges=[],this.gpuType=Qn,this.version=0,this._normalizationScale=t!==void 0?sa(t):void 0}onUploadCallback(){}set needsUpdate(t){t===!0&&this.version++}setUsage(t){return this.usage=t,this}addUpdateRange(t,e){this.updateRanges.push({start:t,count:e})}clearUpdateRanges(){this.updateRanges.length=0}copy(t){return this.name=t.name,this.array=new t.array.constructor(t.array),this.itemSize=t.itemSize,this.count=t.count,this.normalized=t.normalized,this.usage=t.usage,this.gpuType=t.gpuType,this._normalizationScale=t._normalizationScale,this}copyAt(t,e,i){t*=this.itemSize,i*=e.itemSize;for(let a=0,r=this.itemSize;a<r;a++)this.array[t+a]=e.array[i+a];return this}copyArray(t){return this.array.set(t),this}applyMatrix3(t){if(this.itemSize===2)for(let e=0,i=this.count;e<i;e++)gs.fromBufferAttribute(this,e),gs.applyMatrix3(t),this.setXY(e,gs.x,gs.y);else if(this.itemSize===3)for(let e=0,i=this.count;e<i;e++)ve.fromBufferAttribute(this,e),ve.applyMatrix3(t),this.setXYZ(e,ve.x,ve.y,ve.z);return this}applyMatrix4(t){for(let e=0,i=this.count;e<i;e++)ve.fromBufferAttribute(this,e),ve.applyMatrix4(t),this.setXYZ(e,ve.x,ve.y,ve.z);return this}applyNormalMatrix(t){for(let e=0,i=this.count;e<i;e++)ve.fromBufferAttribute(this,e),ve.applyNormalMatrix(t),this.setXYZ(e,ve.x,ve.y,ve.z);return this}transformDirection(t){for(let e=0,i=this.count;e<i;e++)ve.fromBufferAttribute(this,e),ve.transformDirection(t),this.setXYZ(e,ve.x,ve.y,ve.z);return this}set(t,e=0){return this.array.set(t,e),this}getComponent(t,e){let i=this.array[t*this.itemSize+e];return this.normalized&&(i=this._denormalize(i)),i}setComponent(t,e,i){return this.normalized&&(i=this._normalize(i)),this.array[t*this.itemSize+e]=i,this}getX(t){let e=this.array[t*this.itemSize];return this.normalized&&(e=this._denormalize(e)),e}setX(t,e){return this.normalized&&(e=this._normalize(e)),this.array[t*this.itemSize]=e,this}getY(t){let e=this.array[t*this.itemSize+1];return this.normalized&&(e=this._denormalize(e)),e}setY(t,e){return this.normalized&&(e=this._normalize(e)),this.array[t*this.itemSize+1]=e,this}getZ(t){let e=this.array[t*this.itemSize+2];return this.normalized&&(e=this._denormalize(e)),e}setZ(t,e){return this.normalized&&(e=this._normalize(e)),this.array[t*this.itemSize+2]=e,this}getW(t){let e=this.array[t*this.itemSize+3];return this.normalized&&(e=this._denormalize(e)),e}setW(t,e){return this.normalized&&(e=this._normalize(e)),this.array[t*this.itemSize+3]=e,this}setXY(t,e,i){return t*=this.itemSize,this.normalized&&(e=this._normalize(e),i=this._normalize(i)),this.array[t+0]=e,this.array[t+1]=i,this}setXYZ(t,e,i,a){return t*=this.itemSize,this.normalized&&(e=this._normalize(e),i=this._normalize(i),a=this._normalize(a)),this.array[t+0]=e,this.array[t+1]=i,this.array[t+2]=a,this}setXYZW(t,e,i,a,r){return t*=this.itemSize,this.normalized&&(e=this._normalize(e),i=this._normalize(i),a=this._normalize(a),r=this._normalize(r)),this.array[t+0]=e,this.array[t+1]=i,this.array[t+2]=a,this.array[t+3]=r,this}onUpload(t){return this.onUploadCallback=t,this}clone(){return new this.constructor(this.array,this.itemSize).copy(this)}toJSON(){const t={itemSize:this.itemSize,type:this.array.constructor.name,array:Array.from(this.array),normalized:this.normalized};return t.name=this.name,t.usage=this.usage,t.gpuType=this.gpuType,t}dispose(){this.dispatchEvent({type:"dispose"})}_denormalize(t){const e=this._normalizationScale;return e!==void 0?Math.max(t/e,-1):Ir(t,this.array)}_normalize(t){const e=this._normalizationScale;return e!==void 0?Math.round(t*e):Nr(t,this.array)}}class Or extends _n{constructor(t,e,i){super(new Uint16Array(t),e,i)}}class zr extends _n{constructor(t,e,i){super(new Uint32Array(t),e,i)}}class Ne extends _n{constructor(t,e,i){super(new Float32Array(t),e,i)}}const Ro=new ss,zi=new N,Pa=new N;class aa{constructor(t=new N,e=-1){this.isSphere=!0,this.center=t,this.radius=e}set(t,e){return this.center.copy(t),this.radius=e,this}setFromPoints(t,e){const i=this.center;e!==void 0?i.copy(e):Ro.setFromPoints(t).getCenter(i);let a=0;for(let r=0,o=t.length;r<o;r++)a=Math.max(a,i.distanceToSquared(t[r]));return this.radius=Math.sqrt(a),this}copy(t){return this.center.copy(t.center),this.radius=t.radius,this}isEmpty(){return this.radius<0}makeEmpty(){return this.center.set(0,0,0),this.radius=-1,this}containsPoint(t){return t.distanceToSquared(this.center)<=this.radius*this.radius}distanceToPoint(t){return t.distanceTo(this.center)-this.radius}intersectsSphere(t){const e=this.radius+t.radius;return t.center.distanceToSquared(this.center)<=e*e}intersectsBox(t){return t.intersectsSphere(this)}intersectsPlane(t){return Math.abs(t.distanceToPoint(this.center))<=this.radius}clampPoint(t,e){const i=this.center.distanceToSquared(t);return e.copy(t),i>this.radius*this.radius&&(e.sub(this.center).normalize(),e.multiplyScalar(this.radius).add(this.center)),e}getBoundingBox(t){return this.isEmpty()?(t.makeEmpty(),t):(t.set(this.center,this.center),t.expandByScalar(this.radius),t)}applyMatrix4(t){return this.center.applyMatrix4(t),this.radius=this.radius*t.getMaxScaleOnAxis(),this}translate(t){return this.center.add(t),this}expandByPoint(t){if(this.isEmpty())return this.center.copy(t),this.radius=0,this;zi.subVectors(t,this.center);const e=zi.lengthSq();if(e>this.radius*this.radius){const i=Math.sqrt(e),a=(i-this.radius)*.5;this.center.addScaledVector(zi,a/i),this.radius+=a}return this}union(t){return t.isEmpty()?this:this.isEmpty()?(this.copy(t),this):(this.center.equals(t.center)===!0?this.radius=Math.max(this.radius,t.radius):(Pa.subVectors(t.center,this.center).setLength(t.radius),this.expandByPoint(zi.copy(t.center).add(Pa)),this.expandByPoint(zi.copy(t.center).sub(Pa))),this)}equals(t){return t.center.equals(this.center)&&t.radius===this.radius}clone(){return new this.constructor().copy(this)}toJSON(){return{radius:this.radius,center:this.center.toArray()}}fromJSON(t){return this.radius=t.radius,this.center.fromArray(t.center),this}}let Do=0;const $e=new pe,Ia=new Ce,yi=new N,Xe=new ss,Gi=new ss,Se=new N;class Ze extends hi{constructor(){super(),this.isBufferGeometry=!0,Object.defineProperty(this,"id",{value:Do++}),this.uuid=ci(),this.name="",this.type="BufferGeometry",this.index=null,this.indirect=null,this.indirectOffset=0,this.attributes={},this.morphAttributes={},this.morphTargetsRelative=!1,this.groups=[],this.boundingBox=null,this.boundingSphere=null,this.drawRange={start:0,count:1/0},this.userData={},this._transformed=!1}getIndex(){return this.index}setIndex(t){return Array.isArray(t)?this.index=new(co(t)?zr:Or)(t,1):this.index=t,this}setIndirect(t,e=0){return this.indirect=t,this.indirectOffset=e,this}getIndirect(){return this.indirect}getAttribute(t){return this.attributes[t]}setAttribute(t,e){return this.attributes[t]=e,this}deleteAttribute(t){return delete this.attributes[t],this}hasAttribute(t){return this.attributes[t]!==void 0}addGroup(t,e,i=0){this.groups.push({start:t,count:e,materialIndex:i})}clearGroups(){this.groups=[]}setDrawRange(t,e){this.drawRange.start=t,this.drawRange.count=e}applyMatrix4(t){const e=this.attributes.position;e!==void 0&&(e.applyMatrix4(t),e.needsUpdate=!0);const i=this.attributes.normal;if(i!==void 0){const r=new Ot().getNormalMatrix(t);i.applyNormalMatrix(r),i.needsUpdate=!0}const a=this.attributes.tangent;return a!==void 0&&(a.transformDirection(t),a.needsUpdate=!0),this.boundingBox!==null&&this.computeBoundingBox(),this.boundingSphere!==null&&this.computeBoundingSphere(),this._transformed=!0,this}applyQuaternion(t){return $e.makeRotationFromQuaternion(t),this.applyMatrix4($e),this}rotateX(t){return $e.makeRotationX(t),this.applyMatrix4($e),this}rotateY(t){return $e.makeRotationY(t),this.applyMatrix4($e),this}rotateZ(t){return $e.makeRotationZ(t),this.applyMatrix4($e),this}translate(t,e,i){return $e.makeTranslation(t,e,i),this.applyMatrix4($e),this}scale(t,e,i){return $e.makeScale(t,e,i),this.applyMatrix4($e),this}lookAt(t){return Ia.lookAt(t),Ia.updateMatrix(),this.applyMatrix4(Ia.matrix),this}center(){return this.computeBoundingBox(),this.boundingBox.getCenter(yi).negate(),this.translate(yi.x,yi.y,yi.z),this}setFromPoints(t){const e=this.getAttribute("position");if(e===void 0){const i=[];for(let a=0,r=t.length;a<r;a++){const o=t[a];i.push(o.x,o.y,o.z||0)}this.setAttribute("position",new Ne(i,3))}else{const i=Math.min(t.length,e.count);for(let a=0;a<i;a++){const r=t[a];e.setXYZ(a,r.x,r.y,r.z||0)}t.length>e.count&&Ut("BufferGeometry: Buffer size too small for points data. Use .dispose() and create a new geometry."),e.needsUpdate=!0}return this}computeBoundingBox(){this.boundingBox===null&&(this.boundingBox=new ss);const t=this.attributes.position,e=this.morphAttributes.position;if(t&&t.isGLBufferAttribute){ae("BufferGeometry.computeBoundingBox(): GLBufferAttribute requires a manual bounding box.",this),this.boundingBox.set(new N(-1/0,-1/0,-1/0),new N(1/0,1/0,1/0));return}if(t!==void 0){if(this.boundingBox.setFromBufferAttribute(t),e)for(let i=0,a=e.length;i<a;i++){const r=e[i];Xe.setFromBufferAttribute(r),this.morphTargetsRelative?(Se.addVectors(this.boundingBox.min,Xe.min),this.boundingBox.expandByPoint(Se),Se.addVectors(this.boundingBox.max,Xe.max),this.boundingBox.expandByPoint(Se)):(this.boundingBox.expandByPoint(Xe.min),this.boundingBox.expandByPoint(Xe.max))}}else this.boundingBox.makeEmpty();(isNaN(this.boundingBox.min.x)||isNaN(this.boundingBox.min.y)||isNaN(this.boundingBox.min.z))&&ae('BufferGeometry.computeBoundingBox(): Computed min/max have NaN values. The "position" attribute is likely to have NaN values.',this)}computeBoundingSphere(){this.boundingSphere===null&&(this.boundingSphere=new aa);const t=this.attributes.position,e=this.morphAttributes.position;if(t&&t.isGLBufferAttribute){ae("BufferGeometry.computeBoundingSphere(): GLBufferAttribute requires a manual bounding sphere.",this),this.boundingSphere.set(new N,1/0);return}if(t){const i=this.boundingSphere.center;if(Xe.setFromBufferAttribute(t),e)for(let r=0,o=e.length;r<o;r++){const l=e[r];Gi.setFromBufferAttribute(l),this.morphTargetsRelative?(Se.addVectors(Xe.min,Gi.min),Xe.expandByPoint(Se),Se.addVectors(Xe.max,Gi.max),Xe.expandByPoint(Se)):(Xe.expandByPoint(Gi.min),Xe.expandByPoint(Gi.max))}Xe.getCenter(i);let a=0;for(let r=0,o=t.count;r<o;r++)Se.fromBufferAttribute(t,r),a=Math.max(a,i.distanceToSquared(Se));if(e)for(let r=0,o=e.length;r<o;r++){const l=e[r],h=this.morphTargetsRelative;for(let d=0,p=l.count;d<p;d++)Se.fromBufferAttribute(l,d),h&&(yi.fromBufferAttribute(t,d),Se.add(yi)),a=Math.max(a,i.distanceToSquared(Se))}this.boundingSphere.radius=Math.sqrt(a),isNaN(this.boundingSphere.radius)&&ae('BufferGeometry.computeBoundingSphere(): Computed radius is NaN. The "position" attribute is likely to have NaN values.',this)}}computeTangents(){const t=this.index,e=this.attributes;if(t===null||e.position===void 0||e.normal===void 0||e.uv===void 0){ae("BufferGeometry: .computeTangents() failed. Missing required attributes (index, position, normal or uv)");return}const i=e.position,a=e.normal,r=e.uv;let o=this.getAttribute("tangent");(o===void 0||o.count!==i.count)&&(o=new _n(new Float32Array(4*i.count),4),this.setAttribute("tangent",o));const l=[],h=[],d=new Uint8Array(i.count);for(let I=0;I<i.count;I++)l[I]=new N,h[I]=new N;const p=new N,T=new N,u=new N,f=new Wt,x=new Wt,w=new Wt,m=new N,c=new N;function M(I,R,H){d[I]=d[R]=d[H]=1,p.fromBufferAttribute(i,I),T.fromBufferAttribute(i,R),u.fromBufferAttribute(i,H),f.fromBufferAttribute(r,I),x.fromBufferAttribute(r,R),w.fromBufferAttribute(r,H),T.sub(p),u.sub(p),x.sub(f),w.sub(f);const P=1/(x.x*w.y-w.x*x.y);isFinite(P)&&(m.copy(T).multiplyScalar(w.y).addScaledVector(u,-x.y).multiplyScalar(P),c.copy(u).multiplyScalar(x.x).addScaledVector(T,-w.x).multiplyScalar(P),l[I].add(m),l[R].add(m),l[H].add(m),h[I].add(c),h[R].add(c),h[H].add(c))}let S=this.groups;S.length===0&&(S=[{start:0,count:t.count}]);for(let I=0,R=S.length;I<R;++I){const H=S[I],P=H.start,z=H.count;for(let L=P,G=P+z;L<G;L+=3)M(t.getX(L+0),t.getX(L+1),t.getX(L+2))}const E=new N,A=new N,k=new N,Q=new N;function y(I){k.fromBufferAttribute(a,I),Q.copy(k);const R=l[I];E.copy(R),E.sub(k.multiplyScalar(k.dot(R))).normalize(),A.crossVectors(Q,R);const P=A.dot(h[I])<0?-1:1;o.setXYZW(I,E.x,E.y,E.z,P)}for(let I=0,R=i.count;I<R;++I)d[I]&&y(I);this._transformed=!0}computeVertexNormals(){const t=this.index,e=this.getAttribute("position");if(e!==void 0){let i=this.getAttribute("normal");if(i===void 0||i.count!==e.count)i=new _n(new Float32Array(e.count*3),3),this.setAttribute("normal",i);else for(let u=0,f=i.count;u<f;u++)i.setXYZ(u,0,0,0);const a=new N,r=new N,o=new N,l=new N,h=new N,d=new N,p=new N,T=new N;if(t)for(let u=0,f=t.count;u<f;u+=3){const x=t.getX(u+0),w=t.getX(u+1),m=t.getX(u+2);a.fromBufferAttribute(e,x),r.fromBufferAttribute(e,w),o.fromBufferAttribute(e,m),p.subVectors(o,r),T.subVectors(a,r),p.cross(T),l.fromBufferAttribute(i,x),h.fromBufferAttribute(i,w),d.fromBufferAttribute(i,m),l.add(p),h.add(p),d.add(p),i.setXYZ(x,l.x,l.y,l.z),i.setXYZ(w,h.x,h.y,h.z),i.setXYZ(m,d.x,d.y,d.z)}else for(let u=0,f=e.count;u<f;u+=3)a.fromBufferAttribute(e,u+0),r.fromBufferAttribute(e,u+1),o.fromBufferAttribute(e,u+2),p.subVectors(o,r),T.subVectors(a,r),p.cross(T),i.setXYZ(u+0,p.x,p.y,p.z),i.setXYZ(u+1,p.x,p.y,p.z),i.setXYZ(u+2,p.x,p.y,p.z);this.normalizeNormals(),i.needsUpdate=!0}}normalizeNormals(){const t=this.attributes.normal;for(let e=0,i=t.count;e<i;e++)Se.fromBufferAttribute(t,e),Se.normalize(),t.setXYZ(e,Se.x,Se.y,Se.z)}toNonIndexed(){function t(l,h){const d=l.array,p=l.itemSize,T=l.normalized,u=new d.constructor(h.length*p);let f=0,x=0;for(let w=0,m=h.length;w<m;w++){l.isInterleavedBufferAttribute?f=h[w]*l.data.stride+l.offset:f=h[w]*p;for(let c=0;c<p;c++)u[x++]=d[f++]}return new _n(u,p,T)}if(this.index===null)return Ut("BufferGeometry.toNonIndexed(): BufferGeometry is already non-indexed."),this;const e=new Ze,i=this.index.array,a=this.attributes;for(const l in a){const h=a[l],d=t(h,i);e.setAttribute(l,d)}const r=this.morphAttributes;for(const l in r){const h=[],d=r[l];for(let p=0,T=d.length;p<T;p++){const u=d[p],f=t(u,i);h.push(f)}e.morphAttributes[l]=h}e.morphTargetsRelative=this.morphTargetsRelative;const o=this.groups;for(let l=0,h=o.length;l<h;l++){const d=o[l];e.addGroup(d.start,d.count,d.materialIndex)}return e}toJSON(){const t={metadata:{version:4.7,type:"BufferGeometry",generator:"BufferGeometry.toJSON"}};if(t.uuid=this.uuid,t.type=this.parameters!==void 0&&this._transformed===!0?"BufferGeometry":this.type,t.name=this.name,Object.keys(this.userData).length>0&&(t.userData=this.userData),this.parameters!==void 0&&this._transformed!==!0){const h=this.parameters;for(const d in h)h[d]!==void 0&&(t[d]=h[d]);return t}t.data={attributes:{}};const e=this.index;e!==null&&(t.data.index={type:e.array.constructor.name,array:Array.prototype.slice.call(e.array)});const i=this.attributes;for(const h in i){const d=i[h];t.data.attributes[h]=d.toJSON(t.data)}const a={};let r=!1;for(const h in this.morphAttributes){const d=this.morphAttributes[h],p=[];for(let T=0,u=d.length;T<u;T++){const f=d[T];p.push(f.toJSON(t.data))}p.length>0&&(a[h]=p,r=!0)}r&&(t.data.morphAttributes=a,t.data.morphTargetsRelative=this.morphTargetsRelative);const o=this.groups;o.length>0&&(t.data.groups=JSON.parse(JSON.stringify(o)));const l=this.boundingSphere;return l!==null&&(t.data.boundingSphere=l.toJSON()),t}clone(){return new this.constructor().copy(this)}copy(t){this.index=null,this.attributes={},this.morphAttributes={},this.groups=[],this.boundingBox=null,this.boundingSphere=null;const e={};this.name=t.name;const i=t.index;i!==null&&this.setIndex(i.clone());const a=t.attributes;for(const d in a){const p=a[d];this.setAttribute(d,p.clone(e))}const r=t.morphAttributes;for(const d in r){const p=[],T=r[d];for(let u=0,f=T.length;u<f;u++)p.push(T[u].clone(e));this.morphAttributes[d]=p}this.morphTargetsRelative=t.morphTargetsRelative;const o=t.groups;for(let d=0,p=o.length;d<p;d++){const T=o[d];this.addGroup(T.start,T.count,T.materialIndex)}const l=t.boundingBox;l!==null&&(this.boundingBox=l.clone());const h=t.boundingSphere;return h!==null&&(this.boundingSphere=h.clone()),this.drawRange.start=t.drawRange.start,this.drawRange.count=t.drawRange.count,this.userData=t.userData,this._transformed=t._transformed,this}dispose(){this.dispatchEvent({type:"dispose"})}}class Ho{constructor(t,e){this.isInterleavedBuffer=!0,this.array=t,this.stride=e,this.count=t!==void 0?t.length/e:0,this.usage=Fr,this.updateRanges=[],this.version=0,this.uuid=ci()}onUploadCallback(){}set needsUpdate(t){t===!0&&this.version++}setUsage(t){return this.usage=t,this}addUpdateRange(t,e){this.updateRanges.push({start:t,count:e})}clearUpdateRanges(){this.updateRanges.length=0}copy(t){return this.array=new t.array.constructor(t.array),this.count=t.count,this.stride=t.stride,this.usage=t.usage,this}copyAt(t,e,i){t*=this.stride,i*=e.stride;for(let a=0,r=this.stride;a<r;a++)this.array[t+a]=e.array[i+a];return this}set(t,e=0){return this.array.set(t,e),this}clone(t){t.arrayBuffers===void 0&&(t.arrayBuffers={});const e=A1(this.array);t.arrayBuffers[e]===void 0&&(t.arrayBuffers[e]=this.array.slice(0).buffer);const i=new this.array.constructor(t.arrayBuffers[e]),a=new this.constructor(i,this.stride);return a.setUsage(this.usage),a}onUpload(t){return this.onUploadCallback=t,this}toJSON(t){t.arrayBuffers===void 0&&(t.arrayBuffers={});const e=A1(this.array);t.arrayBuffers[e]===void 0&&(t.arrayBuffers[e]=Array.from(new Uint32Array(this.array.slice(0).buffer)));const i={uuid:this.uuid,buffer:e,type:this.array.constructor.name,stride:this.stride};return i.usage=this.usage,i}}function A1(s){return s.buffer._uuid===void 0&&(s.buffer._uuid=ci()),s.byteOffset===0&&s.byteLength===s.buffer.byteLength?s.buffer._uuid:s.buffer._uuid+":"+s.byteOffset+":"+s.byteLength}const Ue=new N;class Ks{constructor(t,e,i,a=!1){this.isInterleavedBufferAttribute=!0,this.name="",this.data=t,this.itemSize=e,this.offset=i,this.normalized=a,this._normalizationScale=t!==void 0?sa(t.array):void 0}get count(){return this.data.count}get array(){return this.data.array}set needsUpdate(t){this.data.needsUpdate=t}applyMatrix4(t){for(let e=0,i=this.data.count;e<i;e++)Ue.fromBufferAttribute(this,e),Ue.applyMatrix4(t),this.setXYZ(e,Ue.x,Ue.y,Ue.z);return this}applyNormalMatrix(t){for(let e=0,i=this.count;e<i;e++)Ue.fromBufferAttribute(this,e),Ue.applyNormalMatrix(t),this.setXYZ(e,Ue.x,Ue.y,Ue.z);return this}transformDirection(t){for(let e=0,i=this.count;e<i;e++)Ue.fromBufferAttribute(this,e),Ue.transformDirection(t),this.setXYZ(e,Ue.x,Ue.y,Ue.z);return this}getComponent(t,e){let i=this.array[t*this.data.stride+this.offset+e];return this.normalized&&(i=this._denormalize(i)),i}setComponent(t,e,i){return this.normalized&&(i=this._normalize(i)),this.data.array[t*this.data.stride+this.offset+e]=i,this}setX(t,e){return this.normalized&&(e=this._normalize(e)),this.data.array[t*this.data.stride+this.offset]=e,this}setY(t,e){return this.normalized&&(e=this._normalize(e)),this.data.array[t*this.data.stride+this.offset+1]=e,this}setZ(t,e){return this.normalized&&(e=this._normalize(e)),this.data.array[t*this.data.stride+this.offset+2]=e,this}setW(t,e){return this.normalized&&(e=this._normalize(e)),this.data.array[t*this.data.stride+this.offset+3]=e,this}getX(t){let e=this.data.array[t*this.data.stride+this.offset];return this.normalized&&(e=this._denormalize(e)),e}getY(t){let e=this.data.array[t*this.data.stride+this.offset+1];return this.normalized&&(e=this._denormalize(e)),e}getZ(t){let e=this.data.array[t*this.data.stride+this.offset+2];return this.normalized&&(e=this._denormalize(e)),e}getW(t){let e=this.data.array[t*this.data.stride+this.offset+3];return this.normalized&&(e=this._denormalize(e)),e}setXY(t,e,i){return t=t*this.data.stride+this.offset,this.normalized&&(e=this._normalize(e),i=this._normalize(i)),this.data.array[t+0]=e,this.data.array[t+1]=i,this}setXYZ(t,e,i,a){return t=t*this.data.stride+this.offset,this.normalized&&(e=this._normalize(e),i=this._normalize(i),a=this._normalize(a)),this.data.array[t+0]=e,this.data.array[t+1]=i,this.data.array[t+2]=a,this}setXYZW(t,e,i,a,r){return t=t*this.data.stride+this.offset,this.normalized&&(e=this._normalize(e),i=this._normalize(i),a=this._normalize(a),r=this._normalize(r)),this.data.array[t+0]=e,this.data.array[t+1]=i,this.data.array[t+2]=a,this.data.array[t+3]=r,this}clone(t){if(t===void 0){Js("InterleavedBufferAttribute.clone(): Cloning an interleaved buffer attribute will de-interleave buffer data.");const e=[];for(let i=0;i<this.count;i++){const a=i*this.data.stride+this.offset;for(let r=0;r<this.itemSize;r++)e.push(this.data.array[a+r])}return new _n(new this.array.constructor(e),this.itemSize,this.normalized)}else return t.interleavedBuffers===void 0&&(t.interleavedBuffers={}),t.interleavedBuffers[this.data.uuid]===void 0&&(t.interleavedBuffers[this.data.uuid]=this.data.clone(t)),new Ks(t.interleavedBuffers[this.data.uuid],this.itemSize,this.offset,this.normalized)}toJSON(t){if(t===void 0){Js("InterleavedBufferAttribute.toJSON(): Serializing an interleaved buffer attribute will de-interleave buffer data.");const e=[];for(let i=0;i<this.count;i++){const a=i*this.data.stride+this.offset;for(let r=0;r<this.itemSize;r++)e.push(this.data.array[a+r])}return{itemSize:this.itemSize,type:this.array.constructor.name,array:e,normalized:this.normalized}}else return t.interleavedBuffers===void 0&&(t.interleavedBuffers={}),t.interleavedBuffers[this.data.uuid]===void 0&&(t.interleavedBuffers[this.data.uuid]=this.data.toJSON(t)),{isInterleavedBufferAttribute:!0,itemSize:this.itemSize,data:this.data.uuid,offset:this.offset,normalized:this.normalized}}_denormalize(t){const e=this._normalizationScale;return e!==void 0?Math.max(t/e,-1):Ir(t,this.data.array)}_normalize(t){const e=this._normalizationScale;return e!==void 0?Math.round(t*e):Nr(t,this.data.array)}}const Na=new N,Fo=new N,Po=new Ot;class zn{constructor(t=new N(1,0,0),e=0){this.isPlane=!0,this.normal=t,this.constant=e}set(t,e){return this.normal.copy(t),this.constant=e,this}setComponents(t,e,i,a){return this.normal.set(t,e,i),this.constant=a,this}setFromNormalAndCoplanarPoint(t,e){return this.normal.copy(t),this.constant=-e.dot(this.normal),this}setFromCoplanarPoints(t,e,i){const a=Na.subVectors(i,e).cross(Fo.subVectors(t,e)).normalize();return this.setFromNormalAndCoplanarPoint(a,t),this}copy(t){return this.normal.copy(t.normal),this.constant=t.constant,this}normalize(){const t=1/this.normal.length();return this.normal.multiplyScalar(t),this.constant*=t,this}negate(){return this.constant*=-1,this.normal.negate(),this}distanceToPoint(t){return this.normal.dot(t)+this.constant}distanceToSphere(t){return this.distanceToPoint(t.center)-t.radius}projectPoint(t,e){return e.copy(t).addScaledVector(this.normal,-this.distanceToPoint(t))}intersectLine(t,e,i=!0){const a=t.delta(Na),r=this.normal.dot(a);if(r===0)return this.distanceToPoint(t.start)===0?e.copy(t.start):null;const o=-(t.start.dot(this.normal)+this.constant)/r;return i===!0&&(o<0||o>1)?null:e.copy(t.start).addScaledVector(a,o)}intersectsLine(t){const e=this.distanceToPoint(t.start),i=this.distanceToPoint(t.end);return e<0&&i>0||i<0&&e>0}intersectsBox(t){return t.intersectsPlane(this)}intersectsSphere(t){return t.intersectsPlane(this)}coplanarPoint(t){return t.copy(this.normal).multiplyScalar(-this.constant)}applyMatrix4(t,e){const i=e||Po.getNormalMatrix(t),a=this.coplanarPoint(Na).applyMatrix4(t),r=this.normal.applyMatrix3(i).normalize();return this.constant=-a.dot(r),this}translate(t){return this.constant-=t.dot(this.normal),this}equals(t){return t.normal.equals(this.normal)&&t.constant===this.constant}clone(){return new this.constructor().copy(this)}toJSON(){return{normal:this.normal.toArray(),constant:this.constant}}fromJSON(t){return this.normal.fromArray(t.normal),this.constant=t.constant,this}}let Io=0;class pi extends hi{constructor(){super(),this.isMaterial=!0,Object.defineProperty(this,"id",{value:Io++}),this.uuid=ci(),this.name="",this.type="Material",this.blending=Ki,this.side=Yn,this.vertexColors=!1,this.opacity=1,this.transparent=!1,this.alphaHash=!1,this.blendSrc=mr,this.blendDst=fr,this.blendEquation=Ci,this.blendSrcAlpha=null,this.blendDstAlpha=null,this.blendEquationAlpha=null,this.blendColor=new $t(0,0,0),this.blendAlpha=0,this.depthFunc=$i,this.depthTest=!0,this.depthWrite=!0,this.stencilWriteMask=255,this.stencilFunc=so,this.stencilRef=0,this.stencilFuncMask=255,this.stencilFail=ga,this.stencilZFail=ga,this.stencilZPass=ga,this.stencilWrite=!1,this.clippingPlanes=null,this.clipIntersection=!1,this.clipShadows=!1,this.shadowSide=null,this.colorWrite=!0,this.precision=null,this.polygonOffset=!1,this.polygonOffsetFactor=0,this.polygonOffsetUnits=0,this.dithering=!1,this.alphaToCoverage=!1,this.premultipliedAlpha=!1,this.forceSinglePass=!1,this.allowOverride=!0,this.visible=!0,this.toneMapped=!0,this.userData={},this.version=0,this._alphaTest=0}get alphaTest(){return this._alphaTest}set alphaTest(t){this._alphaTest>0!=t>0&&this.version++,this._alphaTest=t}onBeforeRender(){}onBeforeCompile(){}customProgramCacheKey(){return this.onBeforeCompile.toString()}setValues(t){if(t!==void 0)for(const e in t){const i=t[e];if(i===void 0){Ut(`Material: parameter '${e}' has value of undefined.`);continue}const a=this[e];if(a===void 0){Ut(`Material: '${e}' is not a property of THREE.${this.type}.`);continue}a&&a.isColor?a.set(i):a&&a.isVector2&&i&&i.isVector2||a&&a.isEuler&&i&&i.isEuler||a&&a.isVector3&&i&&i.isVector3?a.copy(i):this[e]=i}}toJSON(t){const e=t===void 0||typeof t=="string";e&&(t={textures:{},images:{}});const i={metadata:{version:4.7,type:"Material",generator:"Material.toJSON"}};i.uuid=this.uuid,i.type=this.type,i.blending=this.blending,i.side=this.side,i.shadowSide=this.shadowSide,i.vertexColors=this.vertexColors,i.opacity=this.opacity,i.transparent=this.transparent,i.blendSrc=this.blendSrc,i.blendDst=this.blendDst,i.blendEquation=this.blendEquation,i.blendSrcAlpha=this.blendSrcAlpha,i.blendDstAlpha=this.blendDstAlpha,i.blendEquationAlpha=this.blendEquationAlpha,i.blendColor=this.blendColor.getHex(),i.blendAlpha=this.blendAlpha,i.depthFunc=this.depthFunc,i.depthTest=this.depthTest,i.depthWrite=this.depthWrite,i.colorWrite=this.colorWrite,i.clipIntersection=this.clipIntersection,i.clipShadows=this.clipShadows,i.stencilWriteMask=this.stencilWriteMask,i.stencilFunc=this.stencilFunc,i.stencilRef=this.stencilRef,i.stencilFuncMask=this.stencilFuncMask,i.stencilFail=this.stencilFail,i.stencilZFail=this.stencilZFail,i.stencilZPass=this.stencilZPass,i.stencilWrite=this.stencilWrite,i.polygonOffset=this.polygonOffset,i.polygonOffsetFactor=this.polygonOffsetFactor,i.polygonOffsetUnits=this.polygonOffsetUnits,i.dithering=this.dithering,i.alphaTest=this.alphaTest,i.alphaHash=this.alphaHash,i.alphaToCoverage=this.alphaToCoverage,i.premultipliedAlpha=this.premultipliedAlpha,i.forceSinglePass=this.forceSinglePass,i.allowOverride=this.allowOverride,i.visible=this.visible,i.toneMapped=this.toneMapped,i.name=this.name,this.color&&this.color.isColor&&(i.color=this.color.getHex()),this.roughness!==void 0&&(i.roughness=this.roughness),this.metalness!==void 0&&(i.metalness=this.metalness),this.sheen!==void 0&&(i.sheen=this.sheen),this.sheenColor&&this.sheenColor.isColor&&(i.sheenColor=this.sheenColor.getHex()),this.sheenRoughness!==void 0&&(i.sheenRoughness=this.sheenRoughness),this.emissive&&this.emissive.isColor&&(i.emissive=this.emissive.getHex()),this.emissiveIntensity!==void 0&&(i.emissiveIntensity=this.emissiveIntensity),this.specular&&this.specular.isColor&&(i.specular=this.specular.getHex()),this.specularIntensity!==void 0&&(i.specularIntensity=this.specularIntensity),this.specularColor&&this.specularColor.isColor&&(i.specularColor=this.specularColor.getHex()),this.shininess!==void 0&&(i.shininess=this.shininess),this.clearcoat!==void 0&&(i.clearcoat=this.clearcoat),this.clearcoatRoughness!==void 0&&(i.clearcoatRoughness=this.clearcoatRoughness),this.diffuseRoughness!==void 0&&(i.diffuseRoughness=this.diffuseRoughness),this.diffuseRoughnessMap&&this.diffuseRoughnessMap.isTexture&&(i.diffuseRoughnessMap=this.diffuseRoughnessMap.toJSON(t).uuid),this.clearcoatMap&&this.clearcoatMap.isTexture&&(i.clearcoatMap=this.clearcoatMap.toJSON(t).uuid),this.clearcoatRoughnessMap&&this.clearcoatRoughnessMap.isTexture&&(i.clearcoatRoughnessMap=this.clearcoatRoughnessMap.toJSON(t).uuid),this.clearcoatNormalMap&&this.clearcoatNormalMap.isTexture&&(i.clearcoatNormalMap=this.clearcoatNormalMap.toJSON(t).uuid,i.clearcoatNormalScale=this.clearcoatNormalScale.toArray()),this.sheenColorMap&&this.sheenColorMap.isTexture&&(i.sheenColorMap=this.sheenColorMap.toJSON(t).uuid),this.sheenRoughnessMap&&this.sheenRoughnessMap.isTexture&&(i.sheenRoughnessMap=this.sheenRoughnessMap.toJSON(t).uuid),this.dispersion!==void 0&&(i.dispersion=this.dispersion),this.retroreflectivity!==void 0&&(i.retroreflectivity=this.retroreflectivity),this.iridescence!==void 0&&(i.iridescence=this.iridescence),this.iridescenceIOR!==void 0&&(i.iridescenceIOR=this.iridescenceIOR),this.iridescenceThicknessMinimum!==void 0&&(i.iridescenceThicknessMinimum=this.iridescenceThicknessMinimum),this.iridescenceThicknessMaximum!==void 0&&(i.iridescenceThicknessMaximum=this.iridescenceThicknessMaximum),this.iridescenceMap&&this.iridescenceMap.isTexture&&(i.iridescenceMap=this.iridescenceMap.toJSON(t).uuid),this.iridescenceThicknessMap&&this.iridescenceThicknessMap.isTexture&&(i.iridescenceThicknessMap=this.iridescenceThicknessMap.toJSON(t).uuid),this.anisotropy!==void 0&&(i.anisotropy=this.anisotropy),this.anisotropyRotation!==void 0&&(i.anisotropyRotation=this.anisotropyRotation),this.anisotropyMap&&this.anisotropyMap.isTexture&&(i.anisotropyMap=this.anisotropyMap.toJSON(t).uuid),this.map&&this.map.isTexture&&(i.map=this.map.toJSON(t).uuid),this.matcap&&this.matcap.isTexture&&(i.matcap=this.matcap.toJSON(t).uuid),this.alphaMap&&this.alphaMap.isTexture&&(i.alphaMap=this.alphaMap.toJSON(t).uuid),this.lightMap&&this.lightMap.isTexture&&(i.lightMap=this.lightMap.toJSON(t).uuid,i.lightMapIntensity=this.lightMapIntensity),this.aoMap&&this.aoMap.isTexture&&(i.aoMap=this.aoMap.toJSON(t).uuid,i.aoMapIntensity=this.aoMapIntensity),this.bumpMap&&this.bumpMap.isTexture&&(i.bumpMap=this.bumpMap.toJSON(t).uuid,i.bumpScale=this.bumpScale),this.normalMap&&this.normalMap.isTexture&&(i.normalMap=this.normalMap.toJSON(t).uuid,i.normalMapType=this.normalMapType,i.normalScale=this.normalScale.toArray()),this.displacementMap&&this.displacementMap.isTexture&&(i.displacementMap=this.displacementMap.toJSON(t).uuid,i.displacementScale=this.displacementScale,i.displacementBias=this.displacementBias),this.roughnessMap&&this.roughnessMap.isTexture&&(i.roughnessMap=this.roughnessMap.toJSON(t).uuid),this.metalnessMap&&this.metalnessMap.isTexture&&(i.metalnessMap=this.metalnessMap.toJSON(t).uuid),this.emissiveMap&&this.emissiveMap.isTexture&&(i.emissiveMap=this.emissiveMap.toJSON(t).uuid),this.specularMap&&this.specularMap.isTexture&&(i.specularMap=this.specularMap.toJSON(t).uuid),this.specularIntensityMap&&this.specularIntensityMap.isTexture&&(i.specularIntensityMap=this.specularIntensityMap.toJSON(t).uuid),this.specularColorMap&&this.specularColorMap.isTexture&&(i.specularColorMap=this.specularColorMap.toJSON(t).uuid),this.envMap&&this.envMap.isTexture&&(i.envMap=this.envMap.toJSON(t).uuid,this.combine!==void 0&&(i.combine=this.combine)),this.envMapRotation!==void 0&&(i.envMapRotation=this.envMapRotation.toArray()),this.envMapIntensity!==void 0&&(i.envMapIntensity=this.envMapIntensity),this.reflectivity!==void 0&&(i.reflectivity=this.reflectivity),this.refractionRatio!==void 0&&(i.refractionRatio=this.refractionRatio),this.gradientMap&&this.gradientMap.isTexture&&(i.gradientMap=this.gradientMap.toJSON(t).uuid),this.transmission!==void 0&&(i.transmission=this.transmission),this.transmissionMap&&this.transmissionMap.isTexture&&(i.transmissionMap=this.transmissionMap.toJSON(t).uuid),this.thickness!==void 0&&(i.thickness=this.thickness),this.thicknessMap&&this.thicknessMap.isTexture&&(i.thicknessMap=this.thicknessMap.toJSON(t).uuid),this.attenuationDistance!==void 0&&(i.attenuationDistance=this.attenuationDistance),this.attenuationColor!==void 0&&(i.attenuationColor=this.attenuationColor.getHex()),this.size!==void 0&&(i.size=this.size),this.sizeAttenuation!==void 0&&(i.sizeAttenuation=this.sizeAttenuation),Array.isArray(this.clippingPlanes)&&this.clippingPlanes.length>0&&(i.clippingPlanes=this.clippingPlanes.map(r=>r.toJSON())),this.rotation!==void 0&&(i.rotation=this.rotation),this.depthPacking!==void 0&&(i.depthPacking=this.depthPacking),this.linewidth!==void 0&&(i.linewidth=this.linewidth),this.linecap!==void 0&&(i.linecap=this.linecap),this.linejoin!==void 0&&(i.linejoin=this.linejoin),this.dashSize!==void 0&&(i.dashSize=this.dashSize),this.gapSize!==void 0&&(i.gapSize=this.gapSize),this.scale!==void 0&&(i.scale=this.scale),this.wireframe!==void 0&&(i.wireframe=this.wireframe),this.wireframeLinewidth!==void 0&&(i.wireframeLinewidth=this.wireframeLinewidth),this.wireframeLinecap!==void 0&&(i.wireframeLinecap=this.wireframeLinecap),this.wireframeLinejoin!==void 0&&(i.wireframeLinejoin=this.wireframeLinejoin),this.flatShading!==void 0&&(i.flatShading=this.flatShading),this.fog!==void 0&&(i.fog=this.fog),Object.keys(this.userData).length>0&&(i.userData=this.userData);function a(r){const o=[];for(const l in r){const h=r[l];delete h.metadata,o.push(h)}return o}if(e){const r=a(t.textures),o=a(t.images);r.length>0&&(i.textures=r),o.length>0&&(i.images=o)}return i}fromJSON(t,e){if(t.uuid!==void 0&&(this.uuid=t.uuid),t.name!==void 0&&(this.name=t.name),t.color!==void 0&&this.color!==void 0&&this.color.setHex(t.color),t.roughness!==void 0&&(this.roughness=t.roughness),t.metalness!==void 0&&(this.metalness=t.metalness),t.sheen!==void 0&&(this.sheen=t.sheen),t.sheenColor!==void 0&&(this.sheenColor=new $t().setHex(t.sheenColor)),t.sheenRoughness!==void 0&&(this.sheenRoughness=t.sheenRoughness),t.emissive!==void 0&&this.emissive!==void 0&&this.emissive.setHex(t.emissive),t.specular!==void 0&&this.specular!==void 0&&this.specular.setHex(t.specular),t.specularIntensity!==void 0&&(this.specularIntensity=t.specularIntensity),t.specularColor!==void 0&&this.specularColor!==void 0&&this.specularColor.setHex(t.specularColor),t.shininess!==void 0&&(this.shininess=t.shininess),t.clearcoat!==void 0&&(this.clearcoat=t.clearcoat),t.clearcoatRoughness!==void 0&&(this.clearcoatRoughness=t.clearcoatRoughness),t.diffuseRoughness!==void 0&&(this.diffuseRoughness=t.diffuseRoughness),t.dispersion!==void 0&&(this.dispersion=t.dispersion),t.retroreflectivity!==void 0&&(this.retroreflectivity=t.retroreflectivity),t.iridescence!==void 0&&(this.iridescence=t.iridescence),t.iridescenceIOR!==void 0&&(this.iridescenceIOR=t.iridescenceIOR),t.iridescenceThicknessMinimum!==void 0&&(this.iridescenceThicknessMinimum=t.iridescenceThicknessMinimum),t.iridescenceThicknessMaximum!==void 0&&(this.iridescenceThicknessMaximum=t.iridescenceThicknessMaximum),t.iridescenceThicknessRange!==void 0&&(this.iridescenceThicknessMinimum=t.iridescenceThicknessRange[0],this.iridescenceThicknessMaximum=t.iridescenceThicknessRange[1]),t.transmission!==void 0&&(this.transmission=t.transmission),t.thickness!==void 0&&(this.thickness=t.thickness),t.attenuationDistance!==void 0&&(this.attenuationDistance=t.attenuationDistance),t.attenuationColor!==void 0&&this.attenuationColor!==void 0&&this.attenuationColor.setHex(t.attenuationColor),t.anisotropy!==void 0&&(this.anisotropy=t.anisotropy),t.anisotropyRotation!==void 0&&(this.anisotropyRotation=t.anisotropyRotation),t.fog!==void 0&&(this.fog=t.fog),t.flatShading!==void 0&&(this.flatShading=t.flatShading),t.blending!==void 0&&(this.blending=t.blending),t.combine!==void 0&&(this.combine=t.combine),t.side!==void 0&&(this.side=t.side),t.shadowSide!==void 0&&(this.shadowSide=t.shadowSide),t.opacity!==void 0&&(this.opacity=t.opacity),t.transparent!==void 0&&(this.transparent=t.transparent),t.alphaTest!==void 0&&(this.alphaTest=t.alphaTest),t.alphaHash!==void 0&&(this.alphaHash=t.alphaHash),t.depthFunc!==void 0&&(this.depthFunc=t.depthFunc),t.depthTest!==void 0&&(this.depthTest=t.depthTest),t.depthWrite!==void 0&&(this.depthWrite=t.depthWrite),t.colorWrite!==void 0&&(this.colorWrite=t.colorWrite),t.clippingPlanes!==void 0&&(this.clippingPlanes=t.clippingPlanes.map(i=>new zn().fromJSON(i))),t.clipIntersection!==void 0&&(this.clipIntersection=t.clipIntersection),t.clipShadows!==void 0&&(this.clipShadows=t.clipShadows),t.depthPacking!==void 0&&(this.depthPacking=t.depthPacking),t.blendSrc!==void 0&&(this.blendSrc=t.blendSrc),t.blendDst!==void 0&&(this.blendDst=t.blendDst),t.blendEquation!==void 0&&(this.blendEquation=t.blendEquation),t.blendSrcAlpha!==void 0&&(this.blendSrcAlpha=t.blendSrcAlpha),t.blendDstAlpha!==void 0&&(this.blendDstAlpha=t.blendDstAlpha),t.blendEquationAlpha!==void 0&&(this.blendEquationAlpha=t.blendEquationAlpha),t.blendColor!==void 0&&this.blendColor!==void 0&&this.blendColor.setHex(t.blendColor),t.blendAlpha!==void 0&&(this.blendAlpha=t.blendAlpha),t.stencilWriteMask!==void 0&&(this.stencilWriteMask=t.stencilWriteMask),t.stencilFunc!==void 0&&(this.stencilFunc=t.stencilFunc),t.stencilRef!==void 0&&(this.stencilRef=t.stencilRef),t.stencilFuncMask!==void 0&&(this.stencilFuncMask=t.stencilFuncMask),t.stencilFail!==void 0&&(this.stencilFail=t.stencilFail),t.stencilZFail!==void 0&&(this.stencilZFail=t.stencilZFail),t.stencilZPass!==void 0&&(this.stencilZPass=t.stencilZPass),t.stencilWrite!==void 0&&(this.stencilWrite=t.stencilWrite),t.wireframe!==void 0&&(this.wireframe=t.wireframe),t.wireframeLinewidth!==void 0&&(this.wireframeLinewidth=t.wireframeLinewidth),t.wireframeLinecap!==void 0&&(this.wireframeLinecap=t.wireframeLinecap),t.wireframeLinejoin!==void 0&&(this.wireframeLinejoin=t.wireframeLinejoin),t.rotation!==void 0&&(this.rotation=t.rotation),t.linewidth!==void 0&&(this.linewidth=t.linewidth),t.linecap!==void 0&&(this.linecap=t.linecap),t.linejoin!==void 0&&(this.linejoin=t.linejoin),t.dashSize!==void 0&&(this.dashSize=t.dashSize),t.gapSize!==void 0&&(this.gapSize=t.gapSize),t.scale!==void 0&&(this.scale=t.scale),t.polygonOffset!==void 0&&(this.polygonOffset=t.polygonOffset),t.polygonOffsetFactor!==void 0&&(this.polygonOffsetFactor=t.polygonOffsetFactor),t.polygonOffsetUnits!==void 0&&(this.polygonOffsetUnits=t.polygonOffsetUnits),t.dithering!==void 0&&(this.dithering=t.dithering),t.alphaToCoverage!==void 0&&(this.alphaToCoverage=t.alphaToCoverage),t.premultipliedAlpha!==void 0&&(this.premultipliedAlpha=t.premultipliedAlpha),t.forceSinglePass!==void 0&&(this.forceSinglePass=t.forceSinglePass),t.allowOverride!==void 0&&(this.allowOverride=t.allowOverride),t.visible!==void 0&&(this.visible=t.visible),t.toneMapped!==void 0&&(this.toneMapped=t.toneMapped),t.userData!==void 0&&(this.userData=t.userData),t.vertexColors!==void 0&&(typeof t.vertexColors=="number"?this.vertexColors=t.vertexColors>0:this.vertexColors=t.vertexColors),t.size!==void 0&&(this.size=t.size),t.sizeAttenuation!==void 0&&(this.sizeAttenuation=t.sizeAttenuation),t.map!==void 0&&(this.map=e[t.map]||null),t.matcap!==void 0&&(this.matcap=e[t.matcap]||null),t.alphaMap!==void 0&&(this.alphaMap=e[t.alphaMap]||null),t.bumpMap!==void 0&&(this.bumpMap=e[t.bumpMap]||null),t.bumpScale!==void 0&&(this.bumpScale=t.bumpScale),t.normalMap!==void 0&&(this.normalMap=e[t.normalMap]||null),t.normalMapType!==void 0&&(this.normalMapType=t.normalMapType),t.normalScale!==void 0){let i=t.normalScale;Array.isArray(i)===!1&&(i=[i,i]),this.normalScale=new Wt().fromArray(i)}return t.displacementMap!==void 0&&(this.displacementMap=e[t.displacementMap]||null),t.displacementScale!==void 0&&(this.displacementScale=t.displacementScale),t.displacementBias!==void 0&&(this.displacementBias=t.displacementBias),t.roughnessMap!==void 0&&(this.roughnessMap=e[t.roughnessMap]||null),t.metalnessMap!==void 0&&(this.metalnessMap=e[t.metalnessMap]||null),t.emissiveMap!==void 0&&(this.emissiveMap=e[t.emissiveMap]||null),t.emissiveIntensity!==void 0&&(this.emissiveIntensity=t.emissiveIntensity),t.specularMap!==void 0&&(this.specularMap=e[t.specularMap]||null),t.specularIntensityMap!==void 0&&(this.specularIntensityMap=e[t.specularIntensityMap]||null),t.specularColorMap!==void 0&&(this.specularColorMap=e[t.specularColorMap]||null),t.envMap!==void 0&&(this.envMap=e[t.envMap]||null),t.envMapRotation!==void 0&&this.envMapRotation.fromArray(t.envMapRotation),t.envMapIntensity!==void 0&&(this.envMapIntensity=t.envMapIntensity),t.reflectivity!==void 0&&(this.reflectivity=t.reflectivity),t.refractionRatio!==void 0&&(this.refractionRatio=t.refractionRatio),t.lightMap!==void 0&&(this.lightMap=e[t.lightMap]||null),t.lightMapIntensity!==void 0&&(this.lightMapIntensity=t.lightMapIntensity),t.aoMap!==void 0&&(this.aoMap=e[t.aoMap]||null),t.aoMapIntensity!==void 0&&(this.aoMapIntensity=t.aoMapIntensity),t.gradientMap!==void 0&&(this.gradientMap=e[t.gradientMap]||null),t.clearcoatMap!==void 0&&(this.clearcoatMap=e[t.clearcoatMap]||null),t.clearcoatRoughnessMap!==void 0&&(this.clearcoatRoughnessMap=e[t.clearcoatRoughnessMap]||null),t.clearcoatNormalMap!==void 0&&(this.clearcoatNormalMap=e[t.clearcoatNormalMap]||null),t.clearcoatNormalScale!==void 0&&(this.clearcoatNormalScale=new Wt().fromArray(t.clearcoatNormalScale)),t.diffuseRoughnessMap!==void 0&&(this.diffuseRoughnessMap=e[t.diffuseRoughnessMap]||null),t.iridescenceMap!==void 0&&(this.iridescenceMap=e[t.iridescenceMap]||null),t.iridescenceThicknessMap!==void 0&&(this.iridescenceThicknessMap=e[t.iridescenceThicknessMap]||null),t.transmissionMap!==void 0&&(this.transmissionMap=e[t.transmissionMap]||null),t.thicknessMap!==void 0&&(this.thicknessMap=e[t.thicknessMap]||null),t.anisotropyMap!==void 0&&(this.anisotropyMap=e[t.anisotropyMap]||null),t.sheenColorMap!==void 0&&(this.sheenColorMap=e[t.sheenColorMap]||null),t.sheenRoughnessMap!==void 0&&(this.sheenRoughnessMap=e[t.sheenRoughnessMap]||null),this}clone(){return new this.constructor().copy(this)}copy(t){this.name=t.name,this.blending=t.blending,this.side=t.side,this.vertexColors=t.vertexColors,this.opacity=t.opacity,this.transparent=t.transparent,this.blendSrc=t.blendSrc,this.blendDst=t.blendDst,this.blendEquation=t.blendEquation,this.blendSrcAlpha=t.blendSrcAlpha,this.blendDstAlpha=t.blendDstAlpha,this.blendEquationAlpha=t.blendEquationAlpha,this.blendColor.copy(t.blendColor),this.blendAlpha=t.blendAlpha,this.depthFunc=t.depthFunc,this.depthTest=t.depthTest,this.depthWrite=t.depthWrite,this.stencilWriteMask=t.stencilWriteMask,this.stencilFunc=t.stencilFunc,this.stencilRef=t.stencilRef,this.stencilFuncMask=t.stencilFuncMask,this.stencilFail=t.stencilFail,this.stencilZFail=t.stencilZFail,this.stencilZPass=t.stencilZPass,this.stencilWrite=t.stencilWrite;const e=t.clippingPlanes;let i=null;if(e!==null){const a=e.length;i=new Array(a);for(let r=0;r!==a;++r)i[r]=e[r].clone()}return this.clippingPlanes=i,this.clipIntersection=t.clipIntersection,this.clipShadows=t.clipShadows,this.shadowSide=t.shadowSide,this.colorWrite=t.colorWrite,this.precision=t.precision,this.polygonOffset=t.polygonOffset,this.polygonOffsetFactor=t.polygonOffsetFactor,this.polygonOffsetUnits=t.polygonOffsetUnits,this.dithering=t.dithering,this.alphaTest=t.alphaTest,this.alphaHash=t.alphaHash,this.alphaToCoverage=t.alphaToCoverage,this.premultipliedAlpha=t.premultipliedAlpha,this.forceSinglePass=t.forceSinglePass,this.allowOverride=t.allowOverride,this.visible=t.visible,this.toneMapped=t.toneMapped,this.userData=JSON.parse(JSON.stringify(t.userData)),this}dispose(){this.dispatchEvent({type:"dispose"})}set needsUpdate(t){t===!0&&this.version++}}class Gr extends pi{constructor(t){super(),this.isSpriteMaterial=!0,this.type="SpriteMaterial",this.color=new $t(16777215),this.map=null,this.alphaMap=null,this.rotation=0,this.sizeAttenuation=!0,this.transparent=!0,this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.map=t.map,this.alphaMap=t.alphaMap,this.rotation=t.rotation,this.sizeAttenuation=t.sizeAttenuation,this.fog=t.fog,this}}let Mi;const Zi=new N,Ei=new N,bi=new N,ki=new Wt,Wi=new Wt,Zr=new pe,xs=new N,Xi=new N,_s=new N,C1=new Wt,Va=new Wt,L1=new Wt;class No extends Ce{constructor(t=new Gr){if(super(),this.isSprite=!0,this.type="Sprite",Mi===void 0){Mi=new Ze;const e=new Float32Array([-.5,-.5,0,0,0,.5,-.5,0,1,0,.5,.5,0,1,1,-.5,.5,0,0,1]),i=new Ho(e,5);Mi.setIndex([0,1,2,0,2,3]),Mi.setAttribute("position",new Ks(i,3,0,!1)),Mi.setAttribute("uv",new Ks(i,2,3,!1))}this.geometry=Mi,this.material=t,this.center=new Wt(.5,.5),this.count=1}intersectsFrustum(t){return t.intersectsSprite(this)}raycast(t,e){t.camera===null&&ae('Sprite: "Raycaster.camera" needs to be set in order to raycast against sprites.'),Ei.setFromMatrixScale(this.matrixWorld),Zr.copy(t.camera.matrixWorld),this.modelViewMatrix.multiplyMatrices(t.camera.matrixWorldInverse,this.matrixWorld),bi.setFromMatrixPosition(this.modelViewMatrix),t.camera.isPerspectiveCamera&&this.material.sizeAttenuation===!1&&Ei.multiplyScalar(-bi.z);const i=this.material.rotation;let a,r;i!==0&&(r=Math.cos(i),a=Math.sin(i));const o=this.center;vs(xs.set(-.5,-.5,0),bi,o,Ei,a,r),vs(Xi.set(.5,-.5,0),bi,o,Ei,a,r),vs(_s.set(.5,.5,0),bi,o,Ei,a,r),C1.set(0,0),Va.set(1,0),L1.set(1,1);let l=t.ray.intersectTriangle(xs,Xi,_s,!1,Zi);if(l===null&&(vs(Xi.set(-.5,.5,0),bi,o,Ei,a,r),Va.set(0,1),l=t.ray.intersectTriangle(xs,_s,Xi,!1,Zi),l===null))return;const h=t.ray.origin.distanceTo(Zi);h<t.near||h>t.far||e.push({distance:h,point:Zi.clone(),uv:en.getInterpolation(Zi,xs,Xi,_s,C1,Va,L1,new Wt),face:null,object:this})}copy(t,e){return super.copy(t,e),t.center!==void 0&&this.center.copy(t.center),this.material=t.material,this}toJSON(t){const e=super.toJSON(t);return e.object.center=this.center.toArray(),e}}function vs(s,t,e,i,a,r){ki.subVectors(s,e).addScalar(.5).multiply(i),a!==void 0?(Wi.x=r*ki.x-a*ki.y,Wi.y=a*ki.x+r*ki.y):Wi.copy(ki),s.copy(t),s.x+=Wi.x,s.y+=Wi.y,s.applyMatrix4(Zr)}const Sn=new N,Ua=new N,ws=new N,ys=new N;class Wr{constructor(t=new N,e=new N(0,0,-1)){this.origin=t,this.direction=e}set(t,e){return this.origin.copy(t),this.direction.copy(e),this}copy(t){return this.origin.copy(t.origin),this.direction.copy(t.direction),this}at(t,e){return e.copy(this.origin).addScaledVector(this.direction,t)}lookAt(t){return this.direction.copy(t).sub(this.origin).normalize(),this}recast(t){return this.origin.copy(this.at(t,Sn)),this}closestPointToPoint(t,e){e.subVectors(t,this.origin);const i=e.dot(this.direction);return i<0?e.copy(this.origin):e.copy(this.origin).addScaledVector(this.direction,i)}distanceToPoint(t){return Math.sqrt(this.distanceSqToPoint(t))}distanceSqToPoint(t){const e=Sn.subVectors(t,this.origin).dot(this.direction);return e<0?this.origin.distanceToSquared(t):(Sn.copy(this.origin).addScaledVector(this.direction,e),Sn.distanceToSquared(t))}distanceSqToSegment(t,e,i,a){Ua.copy(t).add(e).multiplyScalar(.5),ws.copy(e).sub(t).normalize(),ys.copy(this.origin).sub(Ua);const r=t.distanceTo(e)*.5,o=-this.direction.dot(ws),l=ys.dot(this.direction),h=-ys.dot(ws),d=ys.lengthSq(),p=Math.abs(1-o*o);let T,u,f,x;if(p>0)if(T=o*h-l,u=o*l-h,x=r*p,T>=0)if(u>=-x)if(u<=x){const w=1/p;T*=w,u*=w,f=T*(T+o*u+2*l)+u*(o*T+u+2*h)+d}else u=r,T=Math.max(0,-(o*u+l)),f=-T*T+u*(u+2*h)+d;else u=-r,T=Math.max(0,-(o*u+l)),f=-T*T+u*(u+2*h)+d;else u<=-x?(T=Math.max(0,-(-o*r+l)),u=T>0?-r:Math.min(Math.max(-r,-h),r),f=-T*T+u*(u+2*h)+d):u<=x?(T=0,u=Math.min(Math.max(-r,-h),r),f=u*(u+2*h)+d):(T=Math.max(0,-(o*r+l)),u=T>0?r:Math.min(Math.max(-r,-h),r),f=-T*T+u*(u+2*h)+d);else u=o>0?-r:r,T=Math.max(0,-(o*u+l)),f=-T*T+u*(u+2*h)+d;return i&&i.copy(this.origin).addScaledVector(this.direction,T),a&&a.copy(Ua).addScaledVector(ws,u),f}intersectSphere(t,e){if(t.radius<0)return null;Sn.subVectors(t.center,this.origin);const i=Sn.dot(this.direction),a=Sn.dot(Sn)-i*i,r=t.radius*t.radius;if(a>r)return null;const o=Math.sqrt(r-a),l=i-o,h=i+o;return h<0?null:l<0?this.at(h,e):this.at(l,e)}intersectsSphere(t){return t.radius<0?!1:this.distanceSqToPoint(t.center)<=t.radius*t.radius}distanceToPlane(t){const e=t.normal.dot(this.direction);if(e===0)return t.distanceToPoint(this.origin)===0?0:null;const i=-(this.origin.dot(t.normal)+t.constant)/e;return i>=0?i:null}intersectPlane(t,e){const i=this.distanceToPlane(t);return i===null?null:this.at(i,e)}intersectsPlane(t){const e=t.distanceToPoint(this.origin);return e===0||t.normal.dot(this.direction)*e<0}intersectBox(t,e){let i,a,r,o,l,h;const d=1/this.direction.x,p=1/this.direction.y,T=1/this.direction.z,u=this.origin;return d>=0?(i=(t.min.x-u.x)*d,a=(t.max.x-u.x)*d):(i=(t.max.x-u.x)*d,a=(t.min.x-u.x)*d),p>=0?(r=(t.min.y-u.y)*p,o=(t.max.y-u.y)*p):(r=(t.max.y-u.y)*p,o=(t.min.y-u.y)*p),i>o||r>a||((r>i||isNaN(i))&&(i=r),(o<a||isNaN(a))&&(a=o),T>=0?(l=(t.min.z-u.z)*T,h=(t.max.z-u.z)*T):(l=(t.max.z-u.z)*T,h=(t.min.z-u.z)*T),i>h||l>a)||((l>i||i!==i)&&(i=l),(h<a||a!==a)&&(a=h),a<0)?null:this.at(i>=0?i:a,e)}intersectsBox(t){return this.intersectBox(t,Sn)!==null}intersectTriangle(t,e,i,a,r){const o=this.origin,l=this.direction,h=l.x,d=l.y,p=l.z,T=t.x-o.x,u=t.y-o.y,f=t.z-o.z,x=e.x-o.x,w=e.y-o.y,m=e.z-o.z,c=i.x-o.x,M=i.y-o.y,S=i.z-o.z,E=Math.abs(h),A=Math.abs(d),k=Math.abs(p);let Q,y,I,R,H,P,z,L,G,q,O,rt;if(E>=A&&E>=k?(I=h,P=T,G=x,rt=c,h>=0?(Q=d,y=p,R=u,H=f,z=w,L=m,q=M,O=S):(Q=p,y=d,R=f,H=u,z=m,L=w,q=S,O=M)):A>=k?(I=d,P=u,G=w,rt=M,d>=0?(Q=p,y=h,R=f,H=T,z=m,L=x,q=S,O=c):(Q=h,y=p,R=T,H=f,z=x,L=m,q=c,O=S)):(I=p,P=f,G=m,rt=S,p>=0?(Q=h,y=d,R=T,H=u,z=x,L=w,q=c,O=M):(Q=d,y=h,R=u,H=T,z=w,L=x,q=M,O=c)),I===0)return null;const W=Q/I,X=y/I,st=1/I,Mt=R-W*P,Dt=H-X*P,Y=z-W*G,xt=L-X*G,Et=q-W*rt,it=O-X*rt,at=Et*xt-it*Y,bt=Mt*it-Dt*Et,Zt=Y*Dt-xt*Mt;if(a){if(at<0||bt<0||Zt<0)return null}else if((at<0||bt<0||Zt<0)&&(at>0||bt>0||Zt>0))return null;const kt=at+bt+Zt;if(kt===0)return null;const Nt=st*(at*P+bt*G+Zt*rt);return(kt>0?Nt<0:Nt>0)?null:this.at(Nt/kt,r)}applyMatrix4(t){return this.origin.applyMatrix4(t),this.direction.transformDirection(t),this}equals(t){return t.origin.equals(this.origin)&&t.direction.equals(this.direction)}clone(){return new this.constructor().copy(this)}}class Xr extends pi{constructor(t){super(),this.isMeshBasicMaterial=!0,this.type="MeshBasicMaterial",this.color=new $t(16777215),this.map=null,this.lightMap=null,this.lightMapIntensity=1,this.aoMap=null,this.aoMapIntensity=1,this.specularMap=null,this.alphaMap=null,this.envMap=null,this.envMapRotation=new Kn,this.combine=Tr,this.reflectivity=1,this.refractionRatio=.98,this.wireframe=!1,this.wireframeLinewidth=1,this.wireframeLinecap="round",this.wireframeLinejoin="round",this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.map=t.map,this.lightMap=t.lightMap,this.lightMapIntensity=t.lightMapIntensity,this.aoMap=t.aoMap,this.aoMapIntensity=t.aoMapIntensity,this.specularMap=t.specularMap,this.alphaMap=t.alphaMap,this.envMap=t.envMap,this.envMapRotation.copy(t.envMapRotation),this.combine=t.combine,this.reflectivity=t.reflectivity,this.refractionRatio=t.refractionRatio,this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this.wireframeLinecap=t.wireframeLinecap,this.wireframeLinejoin=t.wireframeLinejoin,this.fog=t.fog,this}}const R1=new pe,si=new Wr,Ms=new aa,D1=new N,Es=new N,bs=new N,ks=new N,Ba=new N,Ss=new N,H1=new N,As=new N;class dn extends Ce{constructor(t=new Ze,e=new Xr){super(),this.isMesh=!0,this.type="Mesh",this.geometry=t,this.material=e,this.morphTargetDictionary=void 0,this.morphTargetInfluences=void 0,this.count=1,this.updateMorphTargets()}copy(t,e){return super.copy(t,e),t.morphTargetInfluences!==void 0?this.morphTargetInfluences=t.morphTargetInfluences.slice():this.morphTargetInfluences=void 0,t.morphTargetDictionary!==void 0?this.morphTargetDictionary=Object.assign({},t.morphTargetDictionary):this.morphTargetDictionary=void 0,this.material=Array.isArray(t.material)?t.material.slice():t.material,this.geometry=t.geometry,this}updateMorphTargets(){const e=this.geometry.morphAttributes,i=Object.keys(e);if(i.length>0){const a=e[i[0]];if(a!==void 0){this.morphTargetInfluences=[],this.morphTargetDictionary={};for(let r=0,o=a.length;r<o;r++){const l=a[r].name||String(r);this.morphTargetInfluences.push(0),this.morphTargetDictionary[l]=r}}}}getVertexPosition(t,e){const i=this.geometry,a=i.attributes.position,r=i.morphAttributes.position,o=i.morphTargetsRelative;e.fromBufferAttribute(a,t);const l=this.morphTargetInfluences;if(r&&l){Ss.set(0,0,0);for(let h=0,d=r.length;h<d;h++){const p=l[h],T=r[h];p!==0&&(Ba.fromBufferAttribute(T,t),o?Ss.addScaledVector(Ba,p):Ss.addScaledVector(Ba.sub(e),p))}e.add(Ss)}return e}intersectsFrustum(t){return t.intersectsObject(this)}raycast(t,e){const i=this.geometry,a=this.material,r=this.matrixWorld;a!==void 0&&(i.boundingSphere===null&&i.computeBoundingSphere(),Ms.copy(i.boundingSphere),Ms.applyMatrix4(r),si.copy(t.ray).recast(t.near),!(Ms.containsPoint(si.origin)===!1&&(si.intersectSphere(Ms,D1)===null||si.origin.distanceToSquared(D1)>(t.far-t.near)**2))&&(R1.copy(r).invert(),si.copy(t.ray).applyMatrix4(R1),!(i.boundingBox!==null&&si.intersectsBox(i.boundingBox)===!1)&&this._computeIntersections(t,e,si)))}_computeIntersections(t,e,i){let a;const r=this.geometry,o=this.material,l=r.index,h=r.attributes.position,d=r.attributes.uv,p=r.attributes.uv1,T=r.attributes.normal,u=r.groups,f=r.drawRange;if(l!==null)if(Array.isArray(o))for(let x=0,w=u.length;x<w;x++){const m=u[x],c=o[m.materialIndex],M=Math.max(m.start,f.start),S=Math.min(l.count,Math.min(m.start+m.count,f.start+f.count));for(let E=M,A=S;E<A;E+=3){const k=l.getX(E),Q=l.getX(E+1),y=l.getX(E+2);a=Cs(this,c,t,i,d,p,T,k,Q,y),a&&(a.faceIndex=Math.floor(E/3),a.face.materialIndex=m.materialIndex,e.push(a))}}else{const x=Math.max(0,f.start),w=Math.min(l.count,f.start+f.count);for(let m=x,c=w;m<c;m+=3){const M=l.getX(m),S=l.getX(m+1),E=l.getX(m+2);a=Cs(this,o,t,i,d,p,T,M,S,E),a&&(a.faceIndex=Math.floor(m/3),e.push(a))}}else if(h!==void 0)if(Array.isArray(o))for(let x=0,w=u.length;x<w;x++){const m=u[x],c=o[m.materialIndex],M=Math.max(m.start,f.start),S=Math.min(h.count,Math.min(m.start+m.count,f.start+f.count));for(let E=M,A=S;E<A;E+=3){const k=E,Q=E+1,y=E+2;a=Cs(this,c,t,i,d,p,T,k,Q,y),a&&(a.faceIndex=Math.floor(E/3),a.face.materialIndex=m.materialIndex,e.push(a))}}else{const x=Math.max(0,f.start),w=Math.min(h.count,f.start+f.count);for(let m=x,c=w;m<c;m+=3){const M=m,S=m+1,E=m+2;a=Cs(this,o,t,i,d,p,T,M,S,E),a&&(a.faceIndex=Math.floor(m/3),e.push(a))}}}}function Vo(s,t,e,i,a,r,o,l){let h;if(t.side===Ge?h=i.intersectTriangle(o,r,a,!0,l):h=i.intersectTriangle(a,r,o,t.side===Yn,l),h===null)return null;As.copy(l),As.applyMatrix4(s.matrixWorld);const d=e.ray.origin.distanceTo(As);return d<e.near||d>e.far?null:{distance:d,point:As.clone(),object:s}}function Cs(s,t,e,i,a,r,o,l,h,d){s.getVertexPosition(l,Es),s.getVertexPosition(h,bs),s.getVertexPosition(d,ks);const p=Vo(s,t,e,i,Es,bs,ks,H1);if(p){const T=new N;en.getBarycoord(H1,Es,bs,ks,T),a&&(p.uv=en.getInterpolatedAttribute(a,l,h,d,T,new Wt)),r&&(p.uv1=en.getInterpolatedAttribute(r,l,h,d,T,new Wt)),o&&(p.normal=en.getInterpolatedAttribute(o,l,h,d,T,new N),p.normal.dot(i.direction)>0&&p.normal.multiplyScalar(-1));const u={a:l,b:h,c:d,normal:new N,materialIndex:0};en.getNormal(Es,bs,ks,u.normal),p.face=u,p.barycoord=T}return p}class Uo extends Ie{constructor(t=null,e=1,i=1,a,r,o,l,h,d=Re,p=Re,T,u){super(null,o,l,h,d,p,a,r,T,u),this.isDataTexture=!0,this.image={data:t,width:e,height:i},this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1}}const ai=new aa,Bo=new Wt(.5,.5),Ls=new N;class is{constructor(t=new zn,e=new zn,i=new zn,a=new zn,r=new zn,o=new zn){this.planes=[t,e,i,a,r,o]}set(t,e,i,a,r,o){const l=this.planes;return l[0].copy(t),l[1].copy(e),l[2].copy(i),l[3].copy(a),l[4].copy(r),l[5].copy(o),this}copy(t){const e=this.planes;for(let i=0;i<6;i++)e[i].copy(t.planes[i]);return this}setFromProjectionMatrix(t,e=ln,i=!1){const a=this.planes,r=t.elements,o=r[0],l=r[1],h=r[2],d=r[3],p=r[4],T=r[5],u=r[6],f=r[7],x=r[8],w=r[9],m=r[10],c=r[11],M=r[12],S=r[13],E=r[14],A=r[15];if(a[0].setComponents(d-o,f-p,c-x,A-M).normalize(),a[1].setComponents(d+o,f+p,c+x,A+M).normalize(),a[2].setComponents(d+l,f+T,c+w,A+S).normalize(),a[3].setComponents(d-l,f-T,c-w,A-S).normalize(),i)a[4].setComponents(h,u,m,E).normalize(),a[5].setComponents(d-h,f-u,c-m,A-E).normalize();else if(a[4].setComponents(d-h,f-u,c-m,A-E).normalize(),e===ln)a[5].setComponents(d+h,f+u,c+m,A+E).normalize();else if(e===ns)a[5].setComponents(h,u,m,E).normalize();else throw new Error("THREE.Frustum.setFromProjectionMatrix(): Invalid coordinate system: "+e);return this}intersectsObject(t){if(t.boundingSphere!==void 0)t.boundingSphere===null&&t.computeBoundingSphere(),ai.copy(t.boundingSphere).applyMatrix4(t.matrixWorld);else{const e=t.geometry;e.boundingSphere===null&&e.computeBoundingSphere(),ai.copy(e.boundingSphere).applyMatrix4(t.matrixWorld)}return this.intersectsSphere(ai)}intersectsSprite(t){ai.center.set(0,0,0);const e=Bo.distanceTo(t.center);return ai.radius=.7071067811865476+e,ai.applyMatrix4(t.matrixWorld),this.intersectsSphere(ai)}intersectsSphere(t){const e=this.planes,i=t.center,a=-t.radius;for(let r=0;r<6;r++)if(e[r].distanceToPoint(i)<a)return!1;return!0}intersectsBox(t){const e=this.planes;for(let i=0;i<6;i++){const a=e[i];if(Ls.x=a.normal.x>0?t.max.x:t.min.x,Ls.y=a.normal.y>0?t.max.y:t.min.y,Ls.z=a.normal.z>0?t.max.z:t.min.z,a.distanceToPoint(Ls)<0)return!1}return!0}containsPoint(t){const e=this.planes;for(let i=0;i<6;i++)if(e[i].distanceToPoint(t)<0)return!1;return!0}clone(){return new this.constructor().copy(this)}}const F1=new pe;class Z2{constructor(){this.coordinateSystem=ln,this._frustums=[],this._count=0}setFromArrayCamera(t){const e=t.cameras,i=this._frustums;for(let a=0;a<e.length;a++){const r=e[a];F1.multiplyMatrices(r.projectionMatrix,r.matrixWorldInverse),i[a]===void 0&&(i[a]=new is),i[a].setFromProjectionMatrix(F1,r.coordinateSystem,r.reversedDepth)}return this._count=e.length,this}getFrustum(t){return this._frustums[t]}intersectsObject(t){const e=this._frustums;for(let i=0;i<this._count;i++)if(e[i].intersectsObject(t))return!0;return!1}intersectsSprite(t){const e=this._frustums;for(let i=0;i<this._count;i++)if(e[i].intersectsSprite(t))return!0;return!1}intersectsSphere(t){const e=this._frustums;for(let i=0;i<this._count;i++)if(e[i].intersectsSphere(t))return!0;return!1}intersectsBox(t){const e=this._frustums;for(let i=0;i<this._count;i++)if(e[i].intersectsBox(t))return!0;return!1}containsPoint(t){const e=this._frustums;for(let i=0;i<this._count;i++)if(e[i].containsPoint(t))return!0;return!1}copy(t){this.coordinateSystem=t.coordinateSystem;const e=this._frustums,i=t._frustums;for(let a=0;a<t._count;a++)e[a]===void 0&&(e[a]=new is),e[a].copy(i[a]);return this._count=t._count,this}clone(){return new Z2().copy(this)}}class Gs extends pi{constructor(t){super(),this.isLineBasicMaterial=!0,this.type="LineBasicMaterial",this.color=new $t(16777215),this.map=null,this.linewidth=1,this.linecap="round",this.linejoin="round",this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.map=t.map,this.linewidth=t.linewidth,this.linecap=t.linecap,this.linejoin=t.linejoin,this.fog=t.fog,this}}const $s=new N,ta=new N,P1=new pe,qi=new Wr,Rs=new aa,Oa=new N,I1=new N;class za extends Ce{constructor(t=new Ze,e=new Gs){super(),this.isLine=!0,this.type="Line",this.geometry=t,this.material=e,this.morphTargetDictionary=void 0,this.morphTargetInfluences=void 0,this.updateMorphTargets()}copy(t,e){return super.copy(t,e),t.morphTargetInfluences!==void 0?this.morphTargetInfluences=t.morphTargetInfluences.slice():this.morphTargetInfluences=void 0,t.morphTargetDictionary!==void 0?this.morphTargetDictionary=Object.assign({},t.morphTargetDictionary):this.morphTargetDictionary=void 0,this.material=Array.isArray(t.material)?t.material.slice():t.material,this.geometry=t.geometry,this}computeLineDistances(){const t=this.geometry;if(t.index===null){const e=t.attributes.position,i=[0];for(let a=1,r=e.count;a<r;a++)$s.fromBufferAttribute(e,a-1),ta.fromBufferAttribute(e,a),i[a]=i[a-1],i[a]+=$s.distanceTo(ta);t.setAttribute("lineDistance",new Ne(i,1))}else Ut("Line.computeLineDistances(): Computation only possible with non-indexed BufferGeometry.");return this}intersectsFrustum(t){return t.intersectsObject(this)}raycast(t,e){const i=this.geometry,a=this.matrixWorld,r=t.params.Line.threshold,o=i.drawRange;if(i.boundingSphere===null&&i.computeBoundingSphere(),Rs.copy(i.boundingSphere),Rs.applyMatrix4(a),Rs.radius+=r,t.ray.intersectsSphere(Rs)===!1)return;P1.copy(a).invert(),qi.copy(t.ray).applyMatrix4(P1);const l=r/((this.scale.x+this.scale.y+this.scale.z)/3),h=l*l,d=this.isLineSegments?2:1,p=i.index,u=i.attributes.position;if(p!==null){const f=Math.max(0,o.start),x=Math.min(p.count,o.start+o.count);for(let w=f,m=x-1;w<m;w+=d){const c=p.getX(w),M=p.getX(w+1),S=Ds(this,t,qi,h,c,M,w);S&&e.push(S)}if(this.isLineLoop){const w=p.getX(x-1),m=p.getX(f),c=Ds(this,t,qi,h,w,m,x-1);c&&e.push(c)}}else{const f=Math.max(0,o.start),x=Math.min(u.count,o.start+o.count);for(let w=f,m=x-1;w<m;w+=d){const c=Ds(this,t,qi,h,w,w+1,w);c&&e.push(c)}if(this.isLineLoop){const w=Ds(this,t,qi,h,x-1,f,x-1);w&&e.push(w)}}}updateMorphTargets(){const e=this.geometry.morphAttributes,i=Object.keys(e);if(i.length>0){const a=e[i[0]];if(a!==void 0){this.morphTargetInfluences=[],this.morphTargetDictionary={};for(let r=0,o=a.length;r<o;r++){const l=a[r].name||String(r);this.morphTargetInfluences.push(0),this.morphTargetDictionary[l]=r}}}}}function Ds(s,t,e,i,a,r,o){const l=s.geometry.attributes.position;if($s.fromBufferAttribute(l,a),ta.fromBufferAttribute(l,r),e.distanceSqToSegment($s,ta,Oa,I1)>i)return;Oa.applyMatrix4(s.matrixWorld);const d=t.ray.origin.distanceTo(Oa);if(!(d<t.near||d>t.far))return{distance:d,point:I1.clone().applyMatrix4(s.matrixWorld),index:o,face:null,faceIndex:null,barycoord:null,object:s}}class qr extends Ie{constructor(t=[],e=Hi,i,a,r,o,l,h,d,p){super(t,e,i,a,r,o,l,h,d,p),this.isCubeTexture=!0,this.flipY=!1}get images(){return this.image}set images(t){this.image=t}}class Oo extends Ie{constructor(t,e,i,a,r,o,l,h,d){super(t,e,i,a,r,o,l,h,d),this.isCanvasTexture=!0,this.needsUpdate=!0}}class Pi extends Ie{constructor(t,e,i=vn,a,r,o,l=Re,h=Re,d,p=Jn,T=1){if(p!==Jn&&p!==qn)throw new Error("THREE.DepthTexture: format must be either THREE.DepthFormat or THREE.DepthStencilFormat");const u={width:t,height:e,depth:T};super(u,a,r,o,l,h,p,i,d),this.isDepthTexture=!0,this.flipY=!1,this.generateMipmaps=!1,this.compareFunction=null}copy(t){return super.copy(t),this.source=new G2(Object.assign({},t.image)),this.compareFunction=t.compareFunction,this}toJSON(t){const e=super.toJSON(t);return e.compareFunction=this.compareFunction,e}}class jr extends Pi{constructor(t,e=vn,i=Hi,a,r,o=Re,l=Re,h,d=Jn){const p={width:t,height:t,depth:1},T=[p,p,p,p,p,p];super(t,t,e,i,a,r,o,l,h,d),this.image=T,this.isCubeDepthTexture=!0,this.isCubeTexture=!0}get images(){return this.image}set images(t){this.image=t}}class Yr extends Ie{constructor(t=null){super(),this.sourceTexture=t,this.isExternalTexture=!0}copy(t){return super.copy(t),this.sourceTexture=t.sourceTexture,this}}class as extends Ze{constructor(t=1,e=1,i=1,a=1,r=1,o=1){super(),this.type="BoxGeometry",this.parameters={width:t,height:e,depth:i,widthSegments:a,heightSegments:r,depthSegments:o};const l=this;a=Math.floor(a),r=Math.floor(r),o=Math.floor(o);const h=[],d=[],p=[],T=[];let u=0,f=0;x("z","y","x",-1,-1,i,e,t,o,r,0),x("z","y","x",1,-1,i,e,-t,o,r,1),x("x","z","y",1,1,t,i,e,a,o,2),x("x","z","y",1,-1,t,i,-e,a,o,3),x("x","y","z",1,-1,t,e,i,a,r,4),x("x","y","z",-1,-1,t,e,-i,a,r,5),this.setIndex(h),this.setAttribute("position",new Ne(d,3)),this.setAttribute("normal",new Ne(p,3)),this.setAttribute("uv",new Ne(T,2));function x(w,m,c,M,S,E,A,k,Q,y,I){const R=E/Q,H=A/y,P=E/2,z=A/2,L=k/2,G=Q+1,q=y+1;let O=0,rt=0;const W=new N;for(let X=0;X<q;X++){const st=X*H-z;for(let Mt=0;Mt<G;Mt++){const Dt=Mt*R-P;W[w]=Dt*M,W[m]=st*S,W[c]=L,d.push(W.x,W.y,W.z),W[w]=0,W[m]=0,W[c]=k>0?1:-1,p.push(W.x,W.y,W.z),T.push(Mt/Q),T.push(1-X/y),O+=1}}for(let X=0;X<y;X++)for(let st=0;st<Q;st++){const Mt=u+st+G*X,Dt=u+st+G*(X+1),Y=u+(st+1)+G*(X+1),xt=u+(st+1)+G*X;h.push(Mt,Dt,xt),h.push(Dt,Y,xt),rt+=6}l.addGroup(f,rt,I),f+=rt,u+=O}}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new as(t.width,t.height,t.depth,t.widthSegments,t.heightSegments,t.depthSegments)}}class ra extends Ze{constructor(t=1,e=1,i=1,a=32,r=1,o=!1,l=0,h=Math.PI*2){super(),this.type="CylinderGeometry",this.parameters={radiusTop:t,radiusBottom:e,height:i,radialSegments:a,heightSegments:r,openEnded:o,thetaStart:l,thetaLength:h};const d=this;a=Math.floor(a),r=Math.floor(r);const p=[],T=[],u=[],f=[];let x=0;const w=[],m=i/2;let c=0;M(),o===!1&&(t>0&&S(!0),e>0&&S(!1)),this.setIndex(p),this.setAttribute("position",new Ne(T,3)),this.setAttribute("normal",new Ne(u,3)),this.setAttribute("uv",new Ne(f,2));function M(){const E=new N,A=new N;let k=0;const Q=(e-t)/i;for(let y=0;y<=r;y++){const I=[],R=y/r,H=R*(e-t)+t;for(let P=0;P<=a;P++){const z=P/a,L=z*h+l,G=Math.sin(L),q=Math.cos(L);A.x=H*G,A.y=-R*i+m,A.z=H*q,T.push(A.x,A.y,A.z),E.set(G,Q,q).normalize(),u.push(E.x,E.y,E.z),f.push(z,1-R),I.push(x++)}w.push(I)}for(let y=0;y<a;y++)for(let I=0;I<r;I++){const R=w[I][y],H=w[I+1][y],P=w[I+1][y+1],z=w[I][y+1];(t>0||I!==0)&&(p.push(R,H,z),k+=3),(e>0||I!==r-1)&&(p.push(H,P,z),k+=3)}d.addGroup(c,k,0),c+=k}function S(E){const A=x,k=new Wt,Q=new N;let y=0;const I=E===!0?t:e,R=E===!0?1:-1;for(let P=1;P<=a;P++)T.push(0,m*R,0),u.push(0,R,0),f.push(.5,.5),x++;const H=x;for(let P=0;P<=a;P++){const L=P/a*h+l,G=Math.cos(L),q=Math.sin(L);Q.x=I*q,Q.y=m*R,Q.z=I*G,T.push(Q.x,Q.y,Q.z),u.push(0,R,0),k.x=G*.5+.5,k.y=q*.5*R+.5,f.push(k.x,k.y),x++}for(let P=0;P<a;P++){const z=A+P,L=H+P;E===!0?p.push(L,L+1,z):p.push(L+1,L,z),y+=3}d.addGroup(c,y,E===!0?1:2),c+=y}}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new ra(t.radiusTop,t.radiusBottom,t.height,t.radialSegments,t.heightSegments,t.openEnded,t.thetaStart,t.thetaLength)}}class W2 extends ra{constructor(t=1,e=1,i=32,a=1,r=!1,o=0,l=Math.PI*2){super(0,t,e,i,a,r,o,l),this.type="ConeGeometry",this.parameters={radius:t,height:e,radialSegments:i,heightSegments:a,openEnded:r,thetaStart:o,thetaLength:l}}static fromJSON(t){return new W2(t.radius,t.height,t.radialSegments,t.heightSegments,t.openEnded,t.thetaStart,t.thetaLength)}}class oa extends Ze{constructor(t=1,e=1,i=1,a=1){super(),this.type="PlaneGeometry",this.parameters={width:t,height:e,widthSegments:i,heightSegments:a};const r=t/2,o=e/2,l=Math.floor(i),h=Math.floor(a),d=l+1,p=h+1,T=t/l,u=e/h,f=[],x=[],w=[],m=[];for(let c=0;c<p;c++){const M=c*u-o;for(let S=0;S<d;S++){const E=S*T-r;x.push(E,-M,0),w.push(0,0,1),m.push(S/l),m.push(1-c/h)}}for(let c=0;c<h;c++)for(let M=0;M<l;M++){const S=M+d*c,E=M+d*(c+1),A=M+1+d*(c+1),k=M+1+d*c;f.push(S,E,k),f.push(E,A,k)}this.setIndex(f),this.setAttribute("position",new Ne(x,3)),this.setAttribute("normal",new Ne(w,3)),this.setAttribute("uv",new Ne(m,2))}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new oa(t.width,t.height,t.widthSegments,t.heightSegments)}}class ea extends Ze{constructor(t=1,e=32,i=16,a=0,r=Math.PI*2,o=0,l=Math.PI){super(),this.type="SphereGeometry",this.parameters={radius:t,widthSegments:e,heightSegments:i,phiStart:a,phiLength:r,thetaStart:o,thetaLength:l},e=Math.max(3,Math.floor(e)),i=Math.max(2,Math.floor(i));const h=Math.min(o+l,Math.PI);let d=0;const p=[],T=new N,u=new N,f=[],x=[],w=[],m=[];for(let c=0;c<=i;c++){const M=[],S=c/i,E=o+S*l,A=t*Math.cos(E),k=Math.sqrt(t*t-A*A);let Q=0;c===0&&o===0?Q=.5/e:c===i&&h===Math.PI&&(Q=-.5/e);for(let y=0;y<=e;y++){const I=y/e,R=a+I*r;T.x=-k*Math.cos(R),T.y=A,T.z=k*Math.sin(R),x.push(T.x,T.y,T.z),u.copy(T).normalize(),w.push(u.x,u.y,u.z),m.push(I+Q,1-S),M.push(d++)}p.push(M)}for(let c=0;c<i;c++)for(let M=0;M<e;M++){const S=p[c][M+1],E=p[c][M],A=p[c+1][M],k=p[c+1][M+1];(c!==0||o>0)&&f.push(S,E,k),(c!==i-1||h<Math.PI)&&f.push(E,A,k)}this.setIndex(f),this.setAttribute("position",new Ne(x,3)),this.setAttribute("normal",new Ne(w,3)),this.setAttribute("uv",new Ne(m,2))}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new ea(t.radius,t.widthSegments,t.heightSegments,t.phiStart,t.phiLength,t.thetaStart,t.thetaLength)}}function Ii(s){const t={};for(const e in s){t[e]={};for(const i in s[e]){const a=s[e][i];if(N1(a))a.isRenderTargetTexture?(Ut("UniformsUtils: Textures of render targets cannot be cloned via cloneUniforms() or mergeUniforms()."),t[e][i]=null):t[e][i]=a.clone();else if(Array.isArray(a))if(N1(a[0])){const r=[];for(let o=0,l=a.length;o<l;o++)r[o]=a[o].clone();t[e][i]=r}else t[e][i]=a.slice();else t[e][i]=a}}return t}function Be(s){const t={};for(let e=0;e<s.length;e++){const i=Ii(s[e]);for(const a in i)t[a]=i[a]}return t}function N1(s){return s&&(s.isColor||s.isMatrix3||s.isMatrix4||s.isVector2||s.isVector3||s.isVector4||s.isTexture||s.isQuaternion)}function zo(s){const t=[];for(let e=0;e<s.length;e++)t.push(s[e].clone());return t}function Jr(s){const t=s.getRenderTarget();return t===null?s.outputColorSpace:t.isXRRenderTarget===!0?t.texture.colorSpace:ee.workingColorSpace}const Go={clone:Ii,merge:Be};var Zo=`void main() {
	gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}`,Wo=`void main() {
	gl_FragColor = vec4( 1.0, 0.0, 0.0, 1.0 );
}`;class li extends pi{constructor(t){super(),this.isShaderMaterial=!0,this.type="ShaderMaterial",this.defines={},this.uniforms={},this.uniformsGroups=[],this.vertexShader=Zo,this.fragmentShader=Wo,this.linewidth=1,this.wireframe=!1,this.wireframeLinewidth=1,this.fog=!1,this.lights=!1,this.clipping=!1,this.forceSinglePass=!0,this.extensions={clipCullDistance:!1,multiDraw:!1},this.defaultAttributeValues={color:[1,1,1],uv:[0,0],uv1:[0,0]},this.index0AttributeName=void 0,this.uniformsNeedUpdate=!1,this.glslVersion=null,t!==void 0&&this.setValues(t)}copy(t){return super.copy(t),this.fragmentShader=t.fragmentShader,this.vertexShader=t.vertexShader,this.uniforms=Ii(t.uniforms),this.uniformsGroups=zo(t.uniformsGroups),this.defines=Object.assign({},t.defines),this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this.fog=t.fog,this.lights=t.lights,this.clipping=t.clipping,this.extensions=Object.assign({},t.extensions),this.glslVersion=t.glslVersion,this.defaultAttributeValues=Object.assign({},t.defaultAttributeValues),this.index0AttributeName=t.index0AttributeName,this.uniformsNeedUpdate=t.uniformsNeedUpdate,this}toJSON(t){const e=super.toJSON(t);e.glslVersion=this.glslVersion,e.uniforms={};for(const a in this.uniforms){const o=this.uniforms[a].value;o&&o.isTexture?e.uniforms[a]={type:"t",value:o.toJSON(t).uuid}:o&&o.isColor?e.uniforms[a]={type:"c",value:o.getHex()}:o&&o.isVector2?e.uniforms[a]={type:"v2",value:o.toArray()}:o&&o.isVector3?e.uniforms[a]={type:"v3",value:o.toArray()}:o&&o.isVector4?e.uniforms[a]={type:"v4",value:o.toArray()}:o&&o.isMatrix3?e.uniforms[a]={type:"m3",value:o.toArray()}:o&&o.isMatrix4?e.uniforms[a]={type:"m4",value:o.toArray()}:e.uniforms[a]={value:o}}Object.keys(this.defines).length>0&&(e.defines=this.defines),e.vertexShader=this.vertexShader,e.fragmentShader=this.fragmentShader,e.lights=this.lights,e.clipping=this.clipping;const i={};for(const a in this.extensions)this.extensions[a]===!0&&(i[a]=!0);return Object.keys(i).length>0&&(e.extensions=i),e}fromJSON(t,e){if(super.fromJSON(t,e),t.uniforms!==void 0)for(const i in t.uniforms){const a=t.uniforms[i];switch(this.uniforms[i]={},a.type){case"t":this.uniforms[i].value=e[a.value]||null;break;case"c":this.uniforms[i].value=new $t().setHex(a.value);break;case"v2":this.uniforms[i].value=new Wt().fromArray(a.value);break;case"v3":this.uniforms[i].value=new N().fromArray(a.value);break;case"v4":this.uniforms[i].value=new Qe().fromArray(a.value);break;case"m3":this.uniforms[i].value=new Ot().fromArray(a.value);break;case"m4":this.uniforms[i].value=new pe().fromArray(a.value);break;default:this.uniforms[i].value=a.value}}if(t.defines!==void 0&&(this.defines=t.defines),t.vertexShader!==void 0&&(this.vertexShader=t.vertexShader),t.fragmentShader!==void 0&&(this.fragmentShader=t.fragmentShader),t.glslVersion!==void 0&&(this.glslVersion=t.glslVersion),t.extensions!==void 0)for(const i in t.extensions)this.extensions[i]=t.extensions[i];return t.lights!==void 0&&(this.lights=t.lights),t.clipping!==void 0&&(this.clipping=t.clipping),this}}class Xo extends li{constructor(t){super(t),this.isRawShaderMaterial=!0,this.type="RawShaderMaterial"}}class Ga extends pi{constructor(t){super(),this.isMeshStandardMaterial=!0,this.type="MeshStandardMaterial",this.defines={STANDARD:""},this.color=new $t(16777215),this.roughness=1,this.metalness=0,this.map=null,this.lightMap=null,this.lightMapIntensity=1,this.aoMap=null,this.aoMapIntensity=1,this.emissive=new $t(0),this.emissiveIntensity=1,this.emissiveMap=null,this.bumpMap=null,this.bumpScale=1,this.normalMap=null,this.normalMapType=D2,this.normalScale=new Wt(1,1),this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.roughnessMap=null,this.metalnessMap=null,this.alphaMap=null,this.envMap=null,this.envMapRotation=new Kn,this.envMapIntensity=1,this.wireframe=!1,this.wireframeLinewidth=1,this.wireframeLinecap="round",this.wireframeLinejoin="round",this.flatShading=!1,this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.defines={STANDARD:""},this.color.copy(t.color),this.roughness=t.roughness,this.metalness=t.metalness,this.map=t.map,this.lightMap=t.lightMap,this.lightMapIntensity=t.lightMapIntensity,this.aoMap=t.aoMap,this.aoMapIntensity=t.aoMapIntensity,this.emissive.copy(t.emissive),this.emissiveMap=t.emissiveMap,this.emissiveIntensity=t.emissiveIntensity,this.bumpMap=t.bumpMap,this.bumpScale=t.bumpScale,this.normalMap=t.normalMap,this.normalMapType=t.normalMapType,this.normalScale.copy(t.normalScale),this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this.roughnessMap=t.roughnessMap,this.metalnessMap=t.metalnessMap,this.alphaMap=t.alphaMap,this.envMap=t.envMap,this.envMapRotation.copy(t.envMapRotation),this.envMapIntensity=t.envMapIntensity,this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this.wireframeLinecap=t.wireframeLinecap,this.wireframeLinejoin=t.wireframeLinejoin,this.flatShading=t.flatShading,this.fog=t.fog,this}}class qo extends pi{constructor(t){super(),this.isMeshDepthMaterial=!0,this.type="MeshDepthMaterial",this.depthPacking=no,this.map=null,this.alphaMap=null,this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.wireframe=!1,this.wireframeLinewidth=1,this.setValues(t)}copy(t){return super.copy(t),this.depthPacking=t.depthPacking,this.map=t.map,this.alphaMap=t.alphaMap,this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this}}class jo extends pi{constructor(t){super(),this.isMeshDistanceMaterial=!0,this.type="MeshDistanceMaterial",this.map=null,this.alphaMap=null,this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.setValues(t)}copy(t){return super.copy(t),this.map=t.map,this.alphaMap=t.alphaMap,this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this}}class Kr extends Ce{static registerNode(t){this.prototype._lightNode=t}constructor(t,e=1){super(),this.isLight=!0,this.type="Light",this.color=new $t(t),this.intensity=e}copy(t,e){return super.copy(t,e),this.color.copy(t.color),this.intensity=t.intensity,this}toJSON(t){const e=super.toJSON(t);return e.object.color=this.color.getHex(),e.object.intensity=this.intensity,e}}const Za=new pe,V1=new N,U1=new N;class Yo{constructor(t){this.camera=t,this.intensity=1,this.bias=0,this.biasNode=null,this.normalBias=0,this.radius=1,this.blurSamples=8,this.mapSize=new Wt(512,512),this.mapType=qe,this.map=null,this.mapPass=null,this.matrix=new pe,this.autoUpdate=!0,this.needsUpdate=!1,this._frustum=new is,this._frameExtents=new Wt(1,1),this._viewportCount=1,this._viewports=[new Qe(0,0,1,1)]}getViewportCount(){return this._viewportCount}getCamera(){return this.camera}getFrustum(){return this._frustum}updateMatrices(t){const e=this.camera;V1.setFromMatrixPosition(t.matrixWorld),e.position.copy(V1),U1.setFromMatrixPosition(t.target.matrixWorld),e.lookAt(U1),e.updateMatrixWorld(),this._updateMatrix(e,this.matrix,this._frustum)}_updateMatrix(t,e,i,a){Za.multiplyMatrices(t.projectionMatrix,t.matrixWorldInverse),i.setFromProjectionMatrix(Za,t.coordinateSystem,t.reversedDepth);const r=this._frameExtents,o=a?a.z/r.x:1,l=a?a.w/r.y:1,h=a?a.x/r.x:0,d=a?a.y/r.y:0;t.coordinateSystem===ns||t.reversedDepth?e.set(.5*o,0,0,.5*o+h,0,.5*l,0,.5*l+d,0,0,1,0,0,0,0,1):e.set(.5*o,0,0,.5*o+h,0,.5*l,0,.5*l+d,0,0,.5,.5,0,0,0,1),e.multiply(Za)}getViewport(t){return this._viewports[t]}getFrameExtents(){return this._frameExtents}dispose(){this.map&&this.map.dispose(),this.mapPass&&this.mapPass.dispose()}copy(t){return this.camera=t.camera.clone(),this.intensity=t.intensity,this.bias=t.bias,this.radius=t.radius,this.autoUpdate=t.autoUpdate,this.needsUpdate=t.needsUpdate,this.normalBias=t.normalBias,this.blurSamples=t.blurSamples,this.mapSize.copy(t.mapSize),this.mapType=t.mapType,this.biasNode=t.biasNode,this}clone(){return new this.constructor().copy(this)}toJSON(){const t={};return t.intensity=this.intensity,t.bias=this.bias,t.normalBias=this.normalBias,t.radius=this.radius,t.blurSamples=this.blurSamples,t.mapSize=this.mapSize.toArray(),t.mapType=this.mapType,t.camera=this.camera.toJSON(!1).object,delete t.camera.matrix,t}}const Hs=new N,Fs=new ui,pn=new N;class $r extends Ce{constructor(){super(),this.isCamera=!0,this.type="Camera",this.matrixWorldInverse=new pe,this.projectionMatrix=new pe,this.projectionMatrixInverse=new pe,this.coordinateSystem=ln,this._reversedDepth=!1}get reversedDepth(){return this._reversedDepth}copy(t,e){return super.copy(t,e),this.matrixWorldInverse.copy(t.matrixWorldInverse),this.projectionMatrix.copy(t.projectionMatrix),this.projectionMatrixInverse.copy(t.projectionMatrixInverse),this.coordinateSystem=t.coordinateSystem,this}getWorldDirection(t){return super.getWorldDirection(t).negate()}updateMatrixWorld(t){super.updateMatrixWorld(t),this.matrixWorld.decompose(Hs,Fs,pn),pn.x===1&&pn.y===1&&pn.z===1?this.matrixWorldInverse.copy(this.matrixWorld).invert():this.matrixWorldInverse.compose(Hs,Fs,pn.set(1,1,1)).invert()}updateWorldMatrix(t,e,i=!1){super.updateWorldMatrix(t,e,i),this.matrixWorld.decompose(Hs,Fs,pn),pn.x===1&&pn.y===1&&pn.z===1?this.matrixWorldInverse.copy(this.matrixWorld).invert():this.matrixWorldInverse.compose(Hs,Fs,pn.set(1,1,1)).invert()}clone(){return new this.constructor().copy(this)}}const On=new N,B1=new Wt,O1=new Wt;class on extends $r{constructor(t=50,e=1,i=.1,a=2e3){super(),this.isPerspectiveCamera=!0,this.type="PerspectiveCamera",this.fov=t,this.zoom=1,this.near=i,this.far=a,this.focus=10,this.aspect=e,this.view=null,this.filmGauge=35,this.filmOffset=0,this.updateProjectionMatrix()}copy(t,e){return super.copy(t,e),this.fov=t.fov,this.zoom=t.zoom,this.near=t.near,this.far=t.far,this.focus=t.focus,this.aspect=t.aspect,this.view=t.view===null?null:Object.assign({},t.view),this.filmGauge=t.filmGauge,this.filmOffset=t.filmOffset,this}setFocalLength(t){const e=.5*this.getFilmHeight()/t;this.fov=H2*2*Math.atan(e),this.updateProjectionMatrix()}getFocalLength(){const t=Math.tan(xa*.5*this.fov);return .5*this.getFilmHeight()/t}getEffectiveFOV(){return H2*2*Math.atan(Math.tan(xa*.5*this.fov)/this.zoom)}getFilmWidth(){return this.filmGauge*Math.min(this.aspect,1)}getFilmHeight(){return this.filmGauge/Math.max(this.aspect,1)}getViewBounds(t,e,i){On.set(-1,-1,.5).applyMatrix4(this.projectionMatrixInverse),e.set(On.x,On.y).multiplyScalar(-t/On.z),On.set(1,1,.5).applyMatrix4(this.projectionMatrixInverse),i.set(On.x,On.y).multiplyScalar(-t/On.z)}getViewSize(t,e){return this.getViewBounds(t,B1,O1),e.subVectors(O1,B1)}setViewOffset(t,e,i,a,r,o){this.aspect=t/e,this.view===null&&(this.view={enabled:!0,fullWidth:1,fullHeight:1,offsetX:0,offsetY:0,width:1,height:1}),this.view.enabled=!0,this.view.fullWidth=t,this.view.fullHeight=e,this.view.offsetX=i,this.view.offsetY=a,this.view.width=r,this.view.height=o,this.updateProjectionMatrix()}clearViewOffset(){this.view!==null&&(this.view.enabled=!1),this.updateProjectionMatrix()}updateProjectionMatrix(){const t=this.near;let e=t*Math.tan(xa*.5*this.fov)/this.zoom,i=2*e,a=this.aspect*i,r=-.5*a;const o=this.view;if(this.view!==null&&this.view.enabled){const h=o.fullWidth,d=o.fullHeight;r+=o.offsetX*a/h,e-=o.offsetY*i/d,a*=o.width/h,i*=o.height/d}const l=this.filmOffset;l!==0&&(r+=t*l/this.getFilmWidth()),this.projectionMatrix.makePerspective(r,r+a,e,e-i,t,this.far,this.coordinateSystem,this.reversedDepth),this.projectionMatrixInverse.copy(this.projectionMatrix).invert()}toJSON(t){const e=super.toJSON(t);return e.object.fov=this.fov,e.object.zoom=this.zoom,e.object.near=this.near,e.object.far=this.far,e.object.focus=this.focus,e.object.aspect=this.aspect,this.view!==null&&(e.object.view=Object.assign({},this.view)),e.object.filmGauge=this.filmGauge,e.object.filmOffset=this.filmOffset,e}}class t3 extends $r{constructor(t=-1,e=1,i=1,a=-1,r=.1,o=2e3){super(),this.isOrthographicCamera=!0,this.type="OrthographicCamera",this.zoom=1,this.view=null,this.left=t,this.right=e,this.top=i,this.bottom=a,this.near=r,this.far=o,this.updateProjectionMatrix()}copy(t,e){return super.copy(t,e),this.left=t.left,this.right=t.right,this.top=t.top,this.bottom=t.bottom,this.near=t.near,this.far=t.far,this.zoom=t.zoom,this.view=t.view===null?null:Object.assign({},t.view),this}setViewOffset(t,e,i,a,r,o){this.view===null&&(this.view={enabled:!0,fullWidth:1,fullHeight:1,offsetX:0,offsetY:0,width:1,height:1}),this.view.enabled=!0,this.view.fullWidth=t,this.view.fullHeight=e,this.view.offsetX=i,this.view.offsetY=a,this.view.width=r,this.view.height=o,this.updateProjectionMatrix()}clearViewOffset(){this.view!==null&&(this.view.enabled=!1),this.updateProjectionMatrix()}updateProjectionMatrix(){const t=(this.right-this.left)/(2*this.zoom),e=(this.top-this.bottom)/(2*this.zoom),i=(this.right+this.left)/2,a=(this.top+this.bottom)/2;let r=i-t,o=i+t,l=a+e,h=a-e;if(this.view!==null&&this.view.enabled){const d=(this.right-this.left)/this.view.fullWidth/this.zoom,p=(this.top-this.bottom)/this.view.fullHeight/this.zoom;r+=d*this.view.offsetX,o=r+d*this.view.width,l-=p*this.view.offsetY,h=l-p*this.view.height}this.projectionMatrix.makeOrthographic(r,o,l,h,this.near,this.far,this.coordinateSystem,this.reversedDepth),this.projectionMatrixInverse.copy(this.projectionMatrix).invert()}toJSON(t){const e=super.toJSON(t);return e.object.zoom=this.zoom,e.object.left=this.left,e.object.right=this.right,e.object.top=this.top,e.object.bottom=this.bottom,e.object.near=this.near,e.object.far=this.far,this.view!==null&&(e.object.view=Object.assign({},this.view)),e}}class Jo extends Yo{constructor(){super(new t3(-5,5,5,-5,.5,500)),this.isDirectionalLightShadow=!0}}class Ko extends Kr{constructor(t,e){super(t,e),this.isDirectionalLight=!0,this.type="DirectionalLight",this.position.copy(Ce.DEFAULT_UP),this.updateMatrix(),this.target=new Ce,this.shadow=new Jo}dispose(){super.dispose(),this.shadow.dispose()}copy(t){return super.copy(t),this.target=t.target.clone(),this.shadow=t.shadow.clone(),this}toJSON(t){const e=super.toJSON(t);return e.object.shadow=this.shadow.toJSON(),e.object.target=this.target.uuid,e}}class $o extends Kr{constructor(t,e){super(t,e),this.isAmbientLight=!0,this.type="AmbientLight"}}const Si=-90,Ai=1;class F2 extends Ce{constructor(t,e,i){super(),this.type="CubeCamera",this.renderTarget=i,this.coordinateSystem=null,this.activeMipmapLevel=0;const a=new on(Si,Ai,t,e);a.layers=this.layers,this.add(a);const r=new on(Si,Ai,t,e);r.layers=this.layers,this.add(r);const o=new on(Si,Ai,t,e);o.layers=this.layers,this.add(o);const l=new on(Si,Ai,t,e);l.layers=this.layers,this.add(l);const h=new on(Si,Ai,t,e);h.layers=this.layers,this.add(h);const d=new on(Si,Ai,t,e);d.layers=this.layers,this.add(d)}updateCoordinateSystem(){const t=this.coordinateSystem,e=this.children.concat(),[i,a,r,o,l,h]=e;for(const d of e)this.remove(d);if(t===ln)i.up.set(0,1,0),i.lookAt(1,0,0),a.up.set(0,1,0),a.lookAt(-1,0,0),r.up.set(0,0,-1),r.lookAt(0,1,0),o.up.set(0,0,1),o.lookAt(0,-1,0),l.up.set(0,1,0),l.lookAt(0,0,1),h.up.set(0,1,0),h.lookAt(0,0,-1);else if(t===ns)i.up.set(0,-1,0),i.lookAt(-1,0,0),a.up.set(0,-1,0),a.lookAt(1,0,0),r.up.set(0,0,1),r.lookAt(0,1,0),o.up.set(0,0,-1),o.lookAt(0,-1,0),l.up.set(0,-1,0),l.lookAt(0,0,1),h.up.set(0,-1,0),h.lookAt(0,0,-1);else throw new Error("THREE.CubeCamera.updateCoordinateSystem(): Invalid coordinate system: "+t);for(const d of e)this.add(d),d.updateMatrixWorld()}update(t,e){this.parent===null&&this.updateMatrixWorld();const{renderTarget:i,activeMipmapLevel:a}=this;this.coordinateSystem!==t.coordinateSystem&&(this.coordinateSystem=t.coordinateSystem,this.updateCoordinateSystem());const[r,o,l,h,d,p]=this.children,T=t.getRenderTarget(),u=t.getActiveCubeFace(),f=t.getActiveMipmapLevel(),x=t.xr.enabled;t.xr.enabled=!1;const w=i.texture.mipmapsAutoUpdate;i.texture.mipmapsAutoUpdate=!1;let m=!1;t.isWebGLRenderer===!0?m=t.state.buffers.depth.getReversed():m=t.reversedDepthBuffer,t.setRenderTarget(i,0,a),m&&t.autoClear===!1&&t.clearDepth(),t.render(e,r),t.setRenderTarget(i,1,a),m&&t.autoClear===!1&&t.clearDepth(),t.render(e,o),t.setRenderTarget(i,2,a),m&&t.autoClear===!1&&t.clearDepth(),t.render(e,l),t.setRenderTarget(i,3,a),m&&t.autoClear===!1&&t.clearDepth(),t.render(e,h),t.setRenderTarget(i,4,a),m&&t.autoClear===!1&&t.clearDepth(),t.render(e,d),i.texture.mipmapsAutoUpdate=w,t.setRenderTarget(i,5,a),m&&t.autoClear===!1&&t.clearDepth(),t.render(e,p),t.setRenderTarget(T,u,f),t.xr.enabled=x,i.texture.needsPMREMUpdate=!0}}class tl extends on{constructor(t=[]){super(),this.isArrayCamera=!0,this.isMultiViewCamera=!1,this.cameras=t,this.perCameraFrustumCulled=!1}}function z1(s,t,e,i){const a=el(i);switch(e){case Ar:return s*t;case Lr:return s*t/a.components*a.byteLength;case B2:return s*t/a.components*a.byteLength;case oi:return s*t*2/a.components*a.byteLength;case O2:return s*t*2/a.components*a.byteLength;case Cr:return s*t*3/a.components*a.byteLength;case gn:return s*t*4/a.components*a.byteLength;case z2:return s*t*4/a.components*a.byteLength;case Vs:case Us:return Math.floor((s+3)/4)*Math.floor((t+3)/4)*8;case Bs:case Os:return Math.floor((s+3)/4)*Math.floor((t+3)/4)*16;case s2:case r2:return Math.max(s,16)*Math.max(t,8)/4;case i2:case a2:return Math.max(s,8)*Math.max(t,8)/2;case o2:case l2:case h2:case c2:return Math.floor((s+3)/4)*Math.floor((t+3)/4)*8;case d2:case Ws:case u2:return Math.floor((s+3)/4)*Math.floor((t+3)/4)*16;case p2:return Math.floor((s+3)/4)*Math.floor((t+3)/4)*16;case m2:return Math.floor((s+4)/5)*Math.floor((t+3)/4)*16;case f2:return Math.floor((s+4)/5)*Math.floor((t+4)/5)*16;case T2:return Math.floor((s+5)/6)*Math.floor((t+4)/5)*16;case Q2:return Math.floor((s+5)/6)*Math.floor((t+5)/6)*16;case g2:return Math.floor((s+7)/8)*Math.floor((t+4)/5)*16;case x2:return Math.floor((s+7)/8)*Math.floor((t+5)/6)*16;case _2:return Math.floor((s+7)/8)*Math.floor((t+7)/8)*16;case v2:return Math.floor((s+9)/10)*Math.floor((t+4)/5)*16;case w2:return Math.floor((s+9)/10)*Math.floor((t+5)/6)*16;case y2:return Math.floor((s+9)/10)*Math.floor((t+7)/8)*16;case M2:return Math.floor((s+9)/10)*Math.floor((t+9)/10)*16;case E2:return Math.floor((s+11)/12)*Math.floor((t+9)/10)*16;case b2:return Math.floor((s+11)/12)*Math.floor((t+11)/12)*16;case k2:case S2:case A2:return Math.ceil(s/4)*Math.ceil(t/4)*16;case C2:case L2:return Math.ceil(s/4)*Math.ceil(t/4)*8;case Xs:case R2:return Math.ceil(s/4)*Math.ceil(t/4)*16}throw new Error(`Unable to determine texture byte length for ${e} format.`)}function el(s){switch(s){case qe:case Er:return{byteLength:1,components:1};case es:case br:case wn:return{byteLength:2,components:1};case V2:case U2:return{byteLength:2,components:4};case vn:case N2:case Qn:return{byteLength:4,components:1};case kr:case Sr:return{byteLength:4,components:3}}throw new Error(`THREE.TextureUtils: Unknown texture type ${s}.`)}typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("register",{detail:{revision:I2}}));typeof window<"u"&&(window.__THREE__?Ut("WARNING: Multiple instances of Three.js being imported."):window.__THREE__=I2);/**
 * @license
 * Copyright 2010-2026 Three.js Authors
 * SPDX-License-Identifier: MIT
 */function e3(){let s=null,t=!1,e=null,i=null;function a(r,o){i=s.requestAnimationFrame(a),e(r,o)}return{start:function(){t!==!0&&e!==null&&s!==null&&(i=s.requestAnimationFrame(a),t=!0)},stop:function(){s!==null&&s.cancelAnimationFrame(i),t=!1},setAnimationLoop:function(r){e=r},setContext:function(r){s=r}}}function nl(s){const t=new WeakMap;function e(l,h){const d=l.array,p=l.usage,T=d.byteLength,u=s.createBuffer();s.bindBuffer(h,u),s.bufferData(h,d,p),l.onUploadCallback();let f;if(d instanceof Float32Array)f=s.FLOAT;else if(typeof Float16Array<"u"&&d instanceof Float16Array)f=s.HALF_FLOAT;else if(d instanceof Uint16Array)l.isFloat16BufferAttribute?f=s.HALF_FLOAT:f=s.UNSIGNED_SHORT;else if(d instanceof Int16Array)f=s.SHORT;else if(d instanceof Uint32Array)f=s.UNSIGNED_INT;else if(d instanceof Int32Array)f=s.INT;else if(d instanceof Int8Array)f=s.BYTE;else if(d instanceof Uint8Array)f=s.UNSIGNED_BYTE;else if(d instanceof Uint8ClampedArray)f=s.UNSIGNED_BYTE;else throw new Error("THREE.WebGLAttributes: Unsupported buffer data format: "+d);return{buffer:u,type:f,bytesPerElement:d.BYTES_PER_ELEMENT,version:l.version,size:T}}function i(l,h,d){const p=h.array,T=h.updateRanges;if(s.bindBuffer(d,l),T.length===0)s.bufferSubData(d,0,p);else{T.sort((f,x)=>f.start-x.start);let u=0;for(let f=1;f<T.length;f++){const x=T[u],w=T[f];w.start<=x.start+x.count+1?x.count=Math.max(x.count,w.start+w.count-x.start):(++u,T[u]=w)}T.length=u+1;for(let f=0,x=T.length;f<x;f++){const w=T[f];s.bufferSubData(d,w.start*p.BYTES_PER_ELEMENT,p,w.start,w.count)}h.clearUpdateRanges()}h.onUploadCallback()}function a(l){return l.isInterleavedBufferAttribute&&(l=l.data),t.get(l)}function r(l){l.isInterleavedBufferAttribute&&(l=l.data);const h=t.get(l);h&&(s.deleteBuffer(h.buffer),t.delete(l))}function o(l,h){if(l.isInterleavedBufferAttribute&&(l=l.data),l.isGLBufferAttribute){const p=t.get(l);(!p||p.version<l.version)&&t.set(l,{buffer:l.buffer,type:l.type,bytesPerElement:l.elementSize,version:l.version});return}const d=t.get(l);if(d===void 0)t.set(l,e(l,h));else if(d.version<l.version){if(d.size!==l.array.byteLength)throw new Error("THREE.WebGLAttributes: The size of the buffer attribute's array buffer does not match the original size. Resizing buffer attributes is not supported.");i(d.buffer,l,h),d.version=l.version}}return{get:a,remove:r,update:o}}var il=`#ifdef USE_ALPHAHASH
	if ( diffuseColor.a < getAlphaHashThreshold( vPosition ) ) discard;
#endif`,sl=`#ifdef USE_ALPHAHASH
	const float ALPHA_HASH_SCALE = 0.05;
	float hash2D( vec2 value ) {
		return fract( 1.0e4 * sin( 17.0 * value.x + 0.1 * value.y ) * ( 0.1 + abs( sin( 13.0 * value.y + value.x ) ) ) );
	}
	float hash3D( vec3 value ) {
		return hash2D( vec2( hash2D( value.xy ), value.z ) );
	}
	float getAlphaHashThreshold( vec3 position ) {
		float maxDeriv = max(
			length( dFdx( position.xyz ) ),
			length( dFdy( position.xyz ) )
		);
		float pixScale = 1.0 / ( ALPHA_HASH_SCALE * maxDeriv );
		vec2 pixScales = vec2(
			exp2( floor( log2( pixScale ) ) ),
			exp2( ceil( log2( pixScale ) ) )
		);
		vec2 alpha = vec2(
			hash3D( floor( pixScales.x * position.xyz ) ),
			hash3D( floor( pixScales.y * position.xyz ) )
		);
		float lerpFactor = fract( log2( pixScale ) );
		float x = ( 1.0 - lerpFactor ) * alpha.x + lerpFactor * alpha.y;
		float a = min( lerpFactor, 1.0 - lerpFactor );
		vec3 cases = vec3(
			x * x / ( 2.0 * a * ( 1.0 - a ) ),
			( x - 0.5 * a ) / ( 1.0 - a ),
			1.0 - ( ( 1.0 - x ) * ( 1.0 - x ) / ( 2.0 * a * ( 1.0 - a ) ) )
		);
		float threshold = ( x < ( 1.0 - a ) )
			? ( ( x < a ) ? cases.x : cases.y )
			: cases.z;
		return clamp( threshold , 1.0e-6, 1.0 );
	}
#endif`,al=`#ifdef USE_ALPHAMAP
	diffuseColor.a *= texture2D( alphaMap, vAlphaMapUv ).g;
#endif`,rl=`#ifdef USE_ALPHAMAP
	uniform sampler2D alphaMap;
#endif`,ol=`#ifdef USE_ALPHATEST
	#ifdef ALPHA_TO_COVERAGE
	diffuseColor.a = smoothstep( alphaTest, alphaTest + fwidth( diffuseColor.a ), diffuseColor.a );
	if ( diffuseColor.a == 0.0 ) discard;
	#else
	if ( diffuseColor.a < alphaTest ) discard;
	#endif
#endif`,ll=`#ifdef USE_ALPHATEST
	uniform float alphaTest;
#endif`,dl=`#ifdef USE_AOMAP
	float ambientOcclusion = ( texture2D( aoMap, vAoMapUv ).r - 1.0 ) * aoMapIntensity + 1.0;
	reflectedLight.indirectDiffuse *= ambientOcclusion;
	#if defined( USE_CLEARCOAT ) 
		clearcoatSpecularIndirect *= ambientOcclusion;
	#endif
	#if defined( USE_SHEEN ) 
		sheenSpecularIndirect *= ambientOcclusion;
	#endif
	#if defined( USE_ENVMAP ) && defined( STANDARD )
		float dotNV = saturate( dot( geometryNormal, geometryViewDir ) );
		reflectedLight.indirectSpecular *= computeSpecularOcclusion( dotNV, ambientOcclusion, material.roughness );
	#endif
#endif`,hl=`#ifdef USE_AOMAP
	uniform sampler2D aoMap;
	uniform float aoMapIntensity;
#endif`,cl=`#ifdef USE_BATCHING
	#if ! defined( GL_ANGLE_multi_draw )
	#define gl_DrawID _gl_DrawID
	uniform int _gl_DrawID;
	#endif
	uniform highp sampler2D batchingTexture;
	uniform highp usampler2D batchingIdTexture;
	mat4 getBatchingMatrix( const in float i ) {
		int size = textureSize( batchingTexture, 0 ).x;
		int j = int( i ) * 4;
		int x = j % size;
		int y = j / size;
		vec4 v1 = texelFetch( batchingTexture, ivec2( x, y ), 0 );
		vec4 v2 = texelFetch( batchingTexture, ivec2( x + 1, y ), 0 );
		vec4 v3 = texelFetch( batchingTexture, ivec2( x + 2, y ), 0 );
		vec4 v4 = texelFetch( batchingTexture, ivec2( x + 3, y ), 0 );
		return mat4( v1, v2, v3, v4 );
	}
	float getIndirectIndex( const in int i ) {
		int size = textureSize( batchingIdTexture, 0 ).x;
		int x = i % size;
		int y = i / size;
		return float( texelFetch( batchingIdTexture, ivec2( x, y ), 0 ).r );
	}
#endif
#ifdef USE_BATCHING_COLOR
	uniform sampler2D batchingColorTexture;
	vec4 getBatchingColor( const in float i ) {
		int size = textureSize( batchingColorTexture, 0 ).x;
		int j = int( i );
		int x = j % size;
		int y = j / size;
		return texelFetch( batchingColorTexture, ivec2( x, y ), 0 );
	}
#endif`,ul=`#ifdef USE_BATCHING
	mat4 batchingMatrix = getBatchingMatrix( getIndirectIndex( gl_DrawID ) );
#endif`,pl=`vec3 transformed = vec3( position );
#ifdef USE_ALPHAHASH
	vPosition = vec3( position );
#endif`,ml=`vec3 objectNormal = vec3( normal );
#ifdef USE_TANGENT
	vec3 objectTangent = vec3( tangent.xyz );
#endif`,fl=`float G_BlinnPhong_Implicit( ) {
	return 0.25;
}
float D_BlinnPhong( const in float shininess, const in float dotNH ) {
	return RECIPROCAL_PI * ( shininess * 0.5 + 1.0 ) * pow( dotNH, shininess );
}
vec3 BRDF_BlinnPhong( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in vec3 specularColor, const in float shininess ) {
	vec3 halfDir = normalize( lightDir + viewDir );
	float dotNH = saturate( dot( normal, halfDir ) );
	float dotVH = saturate( dot( viewDir, halfDir ) );
	vec3 F = F_Schlick( specularColor, 1.0, dotVH );
	float G = G_BlinnPhong_Implicit( );
	float D = D_BlinnPhong( shininess, dotNH );
	return F * ( G * D );
} // validated`,Tl=`#ifdef USE_IRIDESCENCE
	const mat3 XYZ_TO_REC709 = mat3(
		 3.2404542, -0.9692660,  0.0556434,
		-1.5371385,  1.8760108, -0.2040259,
		-0.4985314,  0.0415560,  1.0572252
	);
	vec3 Fresnel0ToIor( vec3 fresnel0 ) {
		vec3 sqrtF0 = sqrt( fresnel0 );
		return ( vec3( 1.0 ) + sqrtF0 ) / ( vec3( 1.0 ) - sqrtF0 );
	}
	vec3 IorToFresnel0( vec3 transmittedIor, float incidentIor ) {
		return pow2( ( transmittedIor - vec3( incidentIor ) ) / ( transmittedIor + vec3( incidentIor ) ) );
	}
	float IorToFresnel0( float transmittedIor, float incidentIor ) {
		return pow2( ( transmittedIor - incidentIor ) / ( transmittedIor + incidentIor ));
	}
	vec3 evalSensitivity( float OPD, vec3 shift ) {
		float phase = 2.0 * PI * OPD * 1.0e-9;
		vec3 val = vec3( 5.4856e-13, 4.4201e-13, 5.2481e-13 );
		vec3 pos = vec3( 1.6810e+06, 1.7953e+06, 2.2084e+06 );
		vec3 var = vec3( 4.3278e+09, 9.3046e+09, 6.6121e+09 );
		vec3 xyz = val * sqrt( 2.0 * PI * var ) * cos( pos * phase + shift ) * exp( - pow2( phase ) * var );
		xyz.x += 9.7470e-14 * sqrt( 2.0 * PI * 4.5282e+09 ) * cos( 2.2399e+06 * phase + shift[ 0 ] ) * exp( - 4.5282e+09 * pow2( phase ) );
		xyz /= 1.0685e-7;
		vec3 rgb = XYZ_TO_REC709 * xyz;
		return rgb;
	}
	vec3 evalIridescence( float outsideIOR, float eta2, float cosTheta1, float thinFilmThickness, vec3 baseF0 ) {
		vec3 I;
		float iridescenceIOR = mix( outsideIOR, eta2, smoothstep( 0.0, 0.03, thinFilmThickness ) );
		float sinTheta2Sq = pow2( outsideIOR / iridescenceIOR ) * ( 1.0 - pow2( cosTheta1 ) );
		float cosTheta2Sq = 1.0 - sinTheta2Sq;
		if ( cosTheta2Sq < 0.0 ) {
			return vec3( 1.0 );
		}
		float cosTheta2 = sqrt( cosTheta2Sq );
		float R0 = IorToFresnel0( iridescenceIOR, outsideIOR );
		float R12 = F_Schlick( R0, 1.0, cosTheta1 );
		float T121 = 1.0 - R12;
		float phi12 = 0.0;
		if ( iridescenceIOR < outsideIOR ) phi12 = PI;
		float phi21 = PI - phi12;
		vec3 baseIOR = Fresnel0ToIor( clamp( baseF0, 0.0, 0.9999 ) );		vec3 R1 = IorToFresnel0( baseIOR, iridescenceIOR );
		vec3 R23 = F_Schlick( R1, 1.0, cosTheta2 );
		vec3 phi23 = vec3( 0.0 );
		if ( baseIOR[ 0 ] < iridescenceIOR ) phi23[ 0 ] = PI;
		if ( baseIOR[ 1 ] < iridescenceIOR ) phi23[ 1 ] = PI;
		if ( baseIOR[ 2 ] < iridescenceIOR ) phi23[ 2 ] = PI;
		float OPD = 2.0 * iridescenceIOR * thinFilmThickness * cosTheta2;
		vec3 phi = vec3( phi21 ) + phi23;
		vec3 R123 = clamp( R12 * R23, 1e-5, 0.9999 );
		vec3 r123 = sqrt( R123 );
		vec3 Rs = pow2( T121 ) * R23 / ( vec3( 1.0 ) - R123 );
		vec3 C0 = R12 + Rs;
		I = C0;
		vec3 Cm = Rs - T121;
		for ( int m = 1; m <= 2; ++ m ) {
			Cm *= r123;
			vec3 Sm = 2.0 * evalSensitivity( float( m ) * OPD, float( m ) * phi );
			I += Cm * Sm;
		}
		return max( I, vec3( 0.0 ) );
	}
#endif`,Ql=`#ifdef USE_BUMPMAP
	uniform sampler2D bumpMap;
	uniform float bumpScale;
	vec2 dHdxy_fwd() {
		vec2 dSTdx = dFdx( vBumpMapUv );
		vec2 dSTdy = dFdy( vBumpMapUv );
		float Hll = bumpScale * texture2D( bumpMap, vBumpMapUv ).x;
		float dBx = bumpScale * texture2D( bumpMap, vBumpMapUv + dSTdx ).x - Hll;
		float dBy = bumpScale * texture2D( bumpMap, vBumpMapUv + dSTdy ).x - Hll;
		return vec2( dBx, dBy );
	}
	vec3 perturbNormalArb( vec3 surf_pos, vec3 surf_norm, vec2 dHdxy, float faceDirection ) {
		vec3 vSigmaX = normalize( dFdx( surf_pos.xyz ) );
		vec3 vSigmaY = normalize( dFdy( surf_pos.xyz ) );
		vec3 vN = surf_norm;
		vec3 R1 = cross( vSigmaY, vN );
		vec3 R2 = cross( vN, vSigmaX );
		float fDet = dot( vSigmaX, R1 ) * faceDirection;
		vec3 vGrad = sign( fDet ) * ( dHdxy.x * R1 + dHdxy.y * R2 );
		return normalize( abs( fDet ) * surf_norm - vGrad );
	}
#endif`,gl=`#if NUM_CLIPPING_PLANES > 0
	vec4 plane;
	#ifdef ALPHA_TO_COVERAGE
		float distanceToPlane, distanceGradient;
		float clipOpacity = 1.0;
		#pragma unroll_loop_start
		for ( int i = 0; i < UNION_CLIPPING_PLANES; i ++ ) {
			plane = clippingPlanes[ i ];
			distanceToPlane = - dot( vClipPosition, plane.xyz ) + plane.w;
			distanceGradient = fwidth( distanceToPlane ) / 2.0;
			clipOpacity *= smoothstep( - distanceGradient, distanceGradient, distanceToPlane );
			if ( clipOpacity == 0.0 ) discard;
		}
		#pragma unroll_loop_end
		#if UNION_CLIPPING_PLANES < NUM_CLIPPING_PLANES
			float unionClipOpacity = 1.0;
			#pragma unroll_loop_start
			for ( int i = UNION_CLIPPING_PLANES; i < NUM_CLIPPING_PLANES; i ++ ) {
				plane = clippingPlanes[ i ];
				distanceToPlane = - dot( vClipPosition, plane.xyz ) + plane.w;
				distanceGradient = fwidth( distanceToPlane ) / 2.0;
				unionClipOpacity *= 1.0 - smoothstep( - distanceGradient, distanceGradient, distanceToPlane );
			}
			#pragma unroll_loop_end
			clipOpacity *= 1.0 - unionClipOpacity;
		#endif
		diffuseColor.a *= clipOpacity;
		if ( diffuseColor.a == 0.0 ) discard;
	#else
		#pragma unroll_loop_start
		for ( int i = 0; i < UNION_CLIPPING_PLANES; i ++ ) {
			plane = clippingPlanes[ i ];
			if ( dot( vClipPosition, plane.xyz ) > plane.w ) discard;
		}
		#pragma unroll_loop_end
		#if UNION_CLIPPING_PLANES < NUM_CLIPPING_PLANES
			bool clipped = true;
			#pragma unroll_loop_start
			for ( int i = UNION_CLIPPING_PLANES; i < NUM_CLIPPING_PLANES; i ++ ) {
				plane = clippingPlanes[ i ];
				clipped = ( dot( vClipPosition, plane.xyz ) > plane.w ) && clipped;
			}
			#pragma unroll_loop_end
			if ( clipped ) discard;
		#endif
	#endif
#endif`,xl=`#if NUM_CLIPPING_PLANES > 0
	varying vec3 vClipPosition;
	uniform vec4 clippingPlanes[ NUM_CLIPPING_PLANES ];
#endif`,_l=`#if NUM_CLIPPING_PLANES > 0
	varying vec3 vClipPosition;
#endif`,vl=`#if NUM_CLIPPING_PLANES > 0
	vClipPosition = - mvPosition.xyz;
#endif`,wl=`#if defined( USE_COLOR ) || defined( USE_COLOR_ALPHA )
	diffuseColor *= vColor;
#endif`,yl=`#if defined( USE_COLOR ) || defined( USE_COLOR_ALPHA )
	varying vec4 vColor;
#endif`,Ml=`#if defined( USE_COLOR ) || defined( USE_COLOR_ALPHA ) || defined( USE_INSTANCING_COLOR ) || defined( USE_BATCHING_COLOR )
	varying vec4 vColor;
#endif`,El=`#if defined( USE_COLOR ) || defined( USE_COLOR_ALPHA ) || defined( USE_INSTANCING_COLOR ) || defined( USE_BATCHING_COLOR )
	vColor = vec4( 1.0 );
#endif
#ifdef USE_COLOR_ALPHA
	vColor *= color;
#elif defined( USE_COLOR )
	vColor.rgb *= color;
#endif
#ifdef USE_INSTANCING_COLOR
	vColor.rgb *= instanceColor.rgb;
#endif
#ifdef USE_BATCHING_COLOR
	vColor *= getBatchingColor( getIndirectIndex( gl_DrawID ) );
#endif`,bl=`#define PI 3.141592653589793
#define PI2 6.283185307179586
#define PI_HALF 1.5707963267948966
#define RECIPROCAL_PI 0.3183098861837907
#define RECIPROCAL_PI2 0.15915494309189535
#define EPSILON 1e-6
#ifndef saturate
#define saturate( a ) clamp( a, 0.0, 1.0 )
#endif
#define whiteComplement( a ) ( 1.0 - saturate( a ) )
float pow2( const in float x ) { return x*x; }
vec3 pow2( const in vec3 x ) { return x*x; }
float pow3( const in float x ) { return x*x*x; }
float pow4( const in float x ) { float x2 = x*x; return x2*x2; }
float max3( const in vec3 v ) { return max( max( v.x, v.y ), v.z ); }
float average( const in vec3 v ) { return dot( v, vec3( 0.3333333 ) ); }
highp float rand( const in vec2 uv ) {
	const highp float a = 12.9898, b = 78.233, c = 43758.5453;
	highp float dt = dot( uv.xy, vec2( a,b ) ), sn = mod( dt, PI );
	return fract( sin( sn ) * c );
}
#ifdef HIGH_PRECISION
	float precisionSafeLength( vec3 v ) { return length( v ); }
#else
	float precisionSafeLength( vec3 v ) {
		float maxComponent = max3( abs( v ) );
		return length( v / maxComponent ) * maxComponent;
	}
#endif
struct IncidentLight {
	vec3 color;
	vec3 direction;
	bool visible;
};
struct ReflectedLight {
	vec3 directDiffuse;
	vec3 directSpecular;
	vec3 indirectDiffuse;
	vec3 indirectSpecular;
};
#ifdef USE_ALPHAHASH
	varying vec3 vPosition;
#endif
vec3 transformDirection( in vec3 dir, in mat4 matrix ) {
	return normalize( ( matrix * vec4( dir, 0.0 ) ).xyz );
}
#define inverseTransformDirection transformDirectionByInverseViewMatrix
vec3 transformNormalByInverseViewMatrix( in vec3 normal, in mat4 viewMatrix ) {
	return normalize( ( vec4( normal, 0.0 ) * viewMatrix ).xyz );
}
vec3 transformDirectionByInverseViewMatrix( in vec3 dir, in mat4 viewMatrix ) {
	return normalize( ( vec4( dir, 0.0 ) * viewMatrix ).xyz );
}
bool isPerspectiveMatrix( mat4 m ) {
	return m[ 2 ][ 3 ] == - 1.0;
}
vec2 equirectUv( in vec3 dir ) {
	float u = atan( dir.z, dir.x ) * RECIPROCAL_PI2 + 0.5;
	float v = asin( clamp( dir.y, - 1.0, 1.0 ) ) * RECIPROCAL_PI + 0.5;
	return vec2( u, v );
}
vec3 BRDF_Lambert( const in vec3 diffuseColor ) {
	return RECIPROCAL_PI * diffuseColor;
}
vec3 F_Schlick( const in vec3 f0, const in float f90, const in float dotVH ) {
	float fresnel = exp2( ( - 5.55473 * dotVH - 6.98316 ) * dotVH );
	return f0 * ( 1.0 - fresnel ) + ( f90 * fresnel );
}
float F_Schlick( const in float f0, const in float f90, const in float dotVH ) {
	float fresnel = exp2( ( - 5.55473 * dotVH - 6.98316 ) * dotVH );
	return f0 * ( 1.0 - fresnel ) + ( f90 * fresnel );
} // validated`,kl=`vec3 transformedNormal = objectNormal;
#ifdef USE_TANGENT
	vec3 transformedTangent = objectTangent;
#endif
#ifdef USE_BATCHING
	mat3 bm = mat3( batchingMatrix );
	transformedNormal /= vec3( dot( bm[ 0 ], bm[ 0 ] ), dot( bm[ 1 ], bm[ 1 ] ), dot( bm[ 2 ], bm[ 2 ] ) );
	transformedNormal = bm * transformedNormal;
	#ifdef USE_TANGENT
		transformedTangent = bm * transformedTangent;
	#endif
#endif
#ifdef USE_INSTANCING
	mat3 im = mat3( instanceMatrix );
	transformedNormal /= vec3( dot( im[ 0 ], im[ 0 ] ), dot( im[ 1 ], im[ 1 ] ), dot( im[ 2 ], im[ 2 ] ) );
	transformedNormal = im * transformedNormal;
	#ifdef USE_TANGENT
		transformedTangent = im * transformedTangent;
	#endif
#endif
transformedNormal = normalMatrix * transformedNormal;
#ifdef FLIP_SIDED
	transformedNormal = - transformedNormal;
#endif
#ifdef USE_TANGENT
	transformedTangent = ( modelViewMatrix * vec4( transformedTangent, 0.0 ) ).xyz;
#endif`,Sl=`#ifdef USE_DISPLACEMENTMAP
	uniform sampler2D displacementMap;
	uniform float displacementScale;
	uniform float displacementBias;
#endif`,Al=`#ifdef USE_DISPLACEMENTMAP
	transformed += normalize( objectNormal ) * ( texture2D( displacementMap, vDisplacementMapUv ).x * displacementScale + displacementBias );
#endif`,Cl=`#ifdef USE_EMISSIVEMAP
	vec4 emissiveColor = texture2D( emissiveMap, vEmissiveMapUv );
	#ifdef DECODE_VIDEO_TEXTURE_EMISSIVE
		emissiveColor = sRGBTransferEOTF( emissiveColor );
	#endif
	totalEmissiveRadiance *= emissiveColor.rgb;
#endif`,Ll=`#ifdef USE_EMISSIVEMAP
	uniform sampler2D emissiveMap;
#endif`,Rl="gl_FragColor = linearToOutputTexel( gl_FragColor );",Dl=`vec4 LinearTransferOETF( in vec4 value ) {
	return value;
}
vec4 sRGBTransferEOTF( in vec4 value ) {
	return vec4( mix( pow( value.rgb * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), value.rgb * 0.0773993808, vec3( lessThanEqual( value.rgb, vec3( 0.04045 ) ) ) ), value.a );
}
vec4 sRGBTransferOETF( in vec4 value ) {
	return vec4( mix( pow( value.rgb, vec3( 0.41666 ) ) * 1.055 - vec3( 0.055 ), value.rgb * 12.92, vec3( lessThanEqual( value.rgb, vec3( 0.0031308 ) ) ) ), value.a );
}`,Hl=`#ifdef USE_ENVMAP
	#ifdef ENV_WORLDPOS
		vec3 cameraToFrag;
		if ( isOrthographic ) {
			cameraToFrag = normalize( vec3( - viewMatrix[ 0 ][ 2 ], - viewMatrix[ 1 ][ 2 ], - viewMatrix[ 2 ][ 2 ] ) );
		} else {
			cameraToFrag = normalize( vWorldPosition - cameraPosition );
		}
		vec3 worldNormal = transformNormalByInverseViewMatrix( normal, viewMatrix );
		#ifdef ENVMAP_MODE_REFLECTION
			vec3 reflectVec = reflect( cameraToFrag, worldNormal );
		#else
			vec3 reflectVec = refract( cameraToFrag, worldNormal, refractionRatio );
		#endif
	#else
		vec3 reflectVec = vReflect;
	#endif
	#ifdef ENVMAP_TYPE_CUBE
		vec4 envColor = textureCube( envMap, envMapRotation * reflectVec );
		#ifdef ENVMAP_BLENDING_MULTIPLY
			outgoingLight = mix( outgoingLight, outgoingLight * envColor.xyz, specularStrength * reflectivity );
		#elif defined( ENVMAP_BLENDING_MIX )
			outgoingLight = mix( outgoingLight, envColor.xyz, specularStrength * reflectivity );
		#elif defined( ENVMAP_BLENDING_ADD )
			outgoingLight += envColor.xyz * specularStrength * reflectivity;
		#endif
	#endif
#endif`,Fl=`#ifdef USE_ENVMAP
	uniform float envMapIntensity;
	uniform mat3 envMapRotation;
	uniform samplerCube envMap;
	#ifdef ENVMAP_TYPE_PMREM
		float roughnessToMip( const in float roughness ) {
			float r = clamp( roughness, 0.0, 1.0 );
			return ENVMAP_MAX_LOD * r * ( 2.0 - r );
		}
	#endif
#endif`,Pl=`#ifdef USE_ENVMAP
	uniform float reflectivity;
	#if defined( USE_BUMPMAP ) || defined( USE_NORMALMAP ) || defined( PHONG ) || defined( LAMBERT )
		#define ENV_WORLDPOS
	#endif
	#ifdef ENV_WORLDPOS
		varying vec3 vWorldPosition;
		uniform float refractionRatio;
	#else
		varying vec3 vReflect;
	#endif
#endif`,Il=`#ifdef USE_ENVMAP
	#if defined( USE_BUMPMAP ) || defined( USE_NORMALMAP ) || defined( PHONG ) || defined( LAMBERT )
		#define ENV_WORLDPOS
	#endif
	#ifdef ENV_WORLDPOS
		
		varying vec3 vWorldPosition;
	#else
		varying vec3 vReflect;
		uniform float refractionRatio;
	#endif
#endif`,Nl=`#ifdef USE_ENVMAP
	#ifdef ENV_WORLDPOS
		vWorldPosition = worldPosition.xyz;
	#else
		vec3 cameraToVertex;
		if ( isOrthographic ) {
			cameraToVertex = normalize( vec3( - viewMatrix[ 0 ][ 2 ], - viewMatrix[ 1 ][ 2 ], - viewMatrix[ 2 ][ 2 ] ) );
		} else {
			cameraToVertex = normalize( worldPosition.xyz - cameraPosition );
		}
		vec3 worldNormal = transformNormalByInverseViewMatrix( transformedNormal, viewMatrix );
		#ifdef ENVMAP_MODE_REFLECTION
			vReflect = reflect( cameraToVertex, worldNormal );
		#else
			vReflect = refract( cameraToVertex, worldNormal, refractionRatio );
		#endif
	#endif
#endif`,Vl=`#ifdef USE_FOG
	vFogDepth = - mvPosition.z;
#endif`,Ul=`#ifdef USE_FOG
	varying float vFogDepth;
#endif`,Bl=`#ifdef USE_FOG
	#ifdef FOG_EXP2
		float fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
	#else
		float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );
	#endif
	gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, fogFactor );
#endif`,Ol=`#ifdef USE_FOG
	uniform vec3 fogColor;
	varying float vFogDepth;
	#ifdef FOG_EXP2
		uniform float fogDensity;
	#else
		uniform float fogNear;
		uniform float fogFar;
	#endif
#endif`,zl=`#ifdef USE_GRADIENTMAP
	uniform sampler2D gradientMap;
#endif
vec3 getGradientIrradiance( vec3 normal, vec3 lightDirection ) {
	float dotNL = dot( normal, lightDirection );
	vec2 coord = vec2( dotNL * 0.5 + 0.5, 0.0 );
	#ifdef USE_GRADIENTMAP
		return vec3( texture2D( gradientMap, coord ).r );
	#else
		vec2 fw = fwidth( coord ) * 0.5;
		return mix( vec3( 0.7 ), vec3( 1.0 ), smoothstep( 0.7 - fw.x, 0.7 + fw.x, coord.x ) );
	#endif
}`,Gl=`#ifdef USE_LIGHTMAP
	uniform sampler2D lightMap;
	uniform float lightMapIntensity;
#endif`,Zl=`LambertMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularStrength = specularStrength;`,Wl=`varying vec3 vViewPosition;
struct LambertMaterial {
	vec3 diffuseColor;
	float specularStrength;
};
void RE_Direct_Lambert( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight ) {
	float dotNL = saturate( dot( geometryNormal, directLight.direction ) );
	vec3 irradiance = dotNL * directLight.color;
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectDiffuse_Lambert( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
#define RE_Direct				RE_Direct_Lambert
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Lambert`,Xl=`uniform bool receiveShadow;
uniform vec3 ambientLightColor;
#if defined( USE_LIGHT_PROBES )
	uniform vec3 lightProbe[ 9 ];
#endif
vec3 shGetIrradianceAt( in vec3 normal, in vec3 shCoefficients[ 9 ] ) {
	float x = normal.x, y = normal.y, z = normal.z;
	vec3 result = shCoefficients[ 0 ] * 0.886227;
	result += shCoefficients[ 1 ] * 2.0 * 0.511664 * y;
	result += shCoefficients[ 2 ] * 2.0 * 0.511664 * z;
	result += shCoefficients[ 3 ] * 2.0 * 0.511664 * x;
	result += shCoefficients[ 4 ] * 2.0 * 0.429043 * x * y;
	result += shCoefficients[ 5 ] * 2.0 * 0.429043 * y * z;
	result += shCoefficients[ 6 ] * ( 0.743125 * z * z - 0.247708 );
	result += shCoefficients[ 7 ] * 2.0 * 0.429043 * x * z;
	result += shCoefficients[ 8 ] * 0.429043 * ( x * x - y * y );
	return result;
}
vec3 getLightProbeIrradiance( const in vec3 lightProbe[ 9 ], const in vec3 normal ) {
	vec3 worldNormal = transformNormalByInverseViewMatrix( normal, viewMatrix );
	vec3 irradiance = shGetIrradianceAt( worldNormal, lightProbe );
	return irradiance;
}
vec3 getAmbientLightIrradiance( const in vec3 ambientLightColor ) {
	vec3 irradiance = ambientLightColor;
	return irradiance;
}
float getDistanceAttenuation( const in float lightDistance, const in float cutoffDistance, const in float decayExponent ) {
	float distanceFalloff = 1.0 / max( pow( lightDistance, decayExponent ), 0.01 );
	if ( cutoffDistance > 0.0 ) {
		distanceFalloff *= pow2( saturate( 1.0 - pow4( lightDistance / cutoffDistance ) ) );
	}
	return distanceFalloff;
}
float getSpotAttenuation( const in float coneCosine, const in float penumbraCosine, const in float angleCosine ) {
	return smoothstep( coneCosine, penumbraCosine, angleCosine );
}
#if NUM_SUN_LIGHTS > 0
	struct SunLight {
		vec3 direction;
		vec3 color;
	};
	uniform SunLight sunLights[ NUM_SUN_LIGHTS ];
	void getSunLightInfo( const in SunLight sunLight, out IncidentLight light ) {
		light.color = sunLight.color;
		light.direction = sunLight.direction;
		light.visible = true;
	}
#endif
#if NUM_DIR_LIGHTS > 0
	struct DirectionalLight {
		vec3 direction;
		vec3 color;
	};
	uniform DirectionalLight directionalLights[ NUM_DIR_LIGHTS ];
	void getDirectionalLightInfo( const in DirectionalLight directionalLight, out IncidentLight light ) {
		light.color = directionalLight.color;
		light.direction = directionalLight.direction;
		light.visible = true;
	}
#endif
#if NUM_POINT_LIGHTS > 0
	struct PointLight {
		vec3 position;
		vec3 color;
		float distance;
		float decay;
	};
	uniform PointLight pointLights[ NUM_POINT_LIGHTS ];
	void getPointLightInfo( const in PointLight pointLight, const in vec3 geometryPosition, out IncidentLight light ) {
		vec3 lVector = pointLight.position - geometryPosition;
		light.direction = normalize( lVector );
		float lightDistance = length( lVector );
		light.color = pointLight.color;
		light.color *= getDistanceAttenuation( lightDistance, pointLight.distance, pointLight.decay );
		light.visible = ( light.color != vec3( 0.0 ) );
	}
#endif
#if NUM_SPOT_LIGHTS > 0
	struct SpotLight {
		vec3 position;
		vec3 direction;
		vec3 color;
		float distance;
		float decay;
		float coneCos;
		float penumbraCos;
	};
	uniform SpotLight spotLights[ NUM_SPOT_LIGHTS ];
	void getSpotLightInfo( const in SpotLight spotLight, const in vec3 geometryPosition, out IncidentLight light ) {
		vec3 lVector = spotLight.position - geometryPosition;
		light.direction = normalize( lVector );
		float angleCos = dot( light.direction, spotLight.direction );
		float spotAttenuation = getSpotAttenuation( spotLight.coneCos, spotLight.penumbraCos, angleCos );
		if ( spotAttenuation > 0.0 ) {
			float lightDistance = length( lVector );
			light.color = spotLight.color * spotAttenuation;
			light.color *= getDistanceAttenuation( lightDistance, spotLight.distance, spotLight.decay );
			light.visible = ( light.color != vec3( 0.0 ) );
		} else {
			light.color = vec3( 0.0 );
			light.visible = false;
		}
	}
#endif
#if NUM_RECT_AREA_LIGHTS > 0
	struct RectAreaLight {
		vec3 color;
		vec3 position;
		vec3 halfWidth;
		vec3 halfHeight;
	};
	uniform sampler2D ltc_1;	uniform sampler2D ltc_2;
	uniform RectAreaLight rectAreaLights[ NUM_RECT_AREA_LIGHTS ];
#endif
#if NUM_HEMI_LIGHTS > 0
	struct HemisphereLight {
		vec3 direction;
		vec3 skyColor;
		vec3 groundColor;
	};
	uniform HemisphereLight hemisphereLights[ NUM_HEMI_LIGHTS ];
	vec3 getHemisphereLightIrradiance( const in HemisphereLight hemiLight, const in vec3 normal ) {
		float dotNL = dot( normal, hemiLight.direction );
		float hemiDiffuseWeight = 0.5 * dotNL + 0.5;
		vec3 irradiance = mix( hemiLight.groundColor, hemiLight.skyColor, hemiDiffuseWeight );
		return irradiance;
	}
#endif
#include <lightprobes_pars_fragment>`,ql=`#ifdef USE_ENVMAP
	vec3 getIBLIrradiance( const in vec3 normal ) {
		#ifdef ENVMAP_TYPE_PMREM
			vec3 worldNormal = transformNormalByInverseViewMatrix( normal, viewMatrix );
			vec4 envMapColor = textureLod( envMap, envMapRotation * worldNormal, ENVMAP_MAX_LOD );
			return PI * envMapColor.rgb * envMapIntensity;
		#else
			return vec3( 0.0 );
		#endif
	}
	vec3 getIBLRadiance( const in vec3 viewDir, const in vec3 normal, const in float roughness ) {
		#ifdef ENVMAP_TYPE_PMREM
			vec3 reflectVec = reflect( - viewDir, normal );
			reflectVec = normalize( mix( reflectVec, normal, pow4( roughness ) ) );
			reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );
			vec4 envMapColor = textureLod( envMap, envMapRotation * reflectVec, roughnessToMip( roughness ) );
			return envMapColor.rgb * envMapIntensity;
		#else
			return vec3( 0.0 );
		#endif
	}
	#ifdef USE_RETROREFLECTION
		vec3 getIBLRetroRadiance( const in vec3 viewDir, const in vec3 normal, const in float roughness ) {
			#ifdef ENVMAP_TYPE_PMREM
				vec3 retroVec = normalize( mix( viewDir, normal, pow4( roughness ) ) );
				retroVec = transformDirectionByInverseViewMatrix( retroVec, viewMatrix );
				vec4 envMapColor = textureLod( envMap, envMapRotation * retroVec, roughnessToMip( roughness ) );
				return envMapColor.rgb * envMapIntensity;
			#else
				return vec3( 0.0 );
			#endif
		}
	#endif
	#ifdef USE_ANISOTROPY
		vec3 getIBLAnisotropyRadiance( const in vec3 viewDir, const in vec3 normal, const in float roughness, const in vec3 bitangent, const in float anisotropy ) {
			#ifdef ENVMAP_TYPE_PMREM
				vec3 bentNormal = cross( bitangent, viewDir );
				bentNormal = normalize( cross( bentNormal, bitangent ) );
				bentNormal = normalize( mix( bentNormal, normal, pow2( pow2( 1.0 - anisotropy * ( 1.0 - roughness ) ) ) ) );
				return getIBLRadiance( viewDir, bentNormal, roughness );
			#else
				return vec3( 0.0 );
			#endif
		}
		#ifdef USE_RETROREFLECTION
			vec3 getIBLAnisotropyRetroRadiance( const in vec3 viewDir, const in vec3 normal, const in float roughness, const in vec3 bitangent, const in float anisotropy ) {
				#ifdef ENVMAP_TYPE_PMREM
					vec3 bentNormal = cross( bitangent, viewDir );
					bentNormal = normalize( cross( bentNormal, bitangent ) );
					bentNormal = normalize( mix( bentNormal, normal, pow2( pow2( 1.0 - anisotropy * ( 1.0 - roughness ) ) ) ) );
					return getIBLRetroRadiance( viewDir, bentNormal, roughness );
				#else
					return vec3( 0.0 );
				#endif
			}
		#endif
	#endif
#endif`,jl=`ToonMaterial material;
material.diffuseColor = diffuseColor.rgb;`,Yl=`varying vec3 vViewPosition;
struct ToonMaterial {
	vec3 diffuseColor;
};
void RE_Direct_Toon( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in ToonMaterial material, inout ReflectedLight reflectedLight ) {
	vec3 irradiance = getGradientIrradiance( geometryNormal, directLight.direction ) * directLight.color;
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectDiffuse_Toon( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in ToonMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
#define RE_Direct				RE_Direct_Toon
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Toon`,Jl=`BlinnPhongMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularColor = specular;
material.specularShininess = shininess;
material.specularStrength = specularStrength;`,Kl=`varying vec3 vViewPosition;
struct BlinnPhongMaterial {
	vec3 diffuseColor;
	vec3 specularColor;
	float specularShininess;
	float specularStrength;
};
void RE_Direct_BlinnPhong( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in BlinnPhongMaterial material, inout ReflectedLight reflectedLight ) {
	float dotNL = saturate( dot( geometryNormal, directLight.direction ) );
	vec3 irradiance = dotNL * directLight.color;
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
	reflectedLight.directSpecular += irradiance * BRDF_BlinnPhong( directLight.direction, geometryViewDir, geometryNormal, material.specularColor, material.specularShininess ) * material.specularStrength;
}
void RE_IndirectDiffuse_BlinnPhong( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in BlinnPhongMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
#define RE_Direct				RE_Direct_BlinnPhong
#define RE_IndirectDiffuse		RE_IndirectDiffuse_BlinnPhong`,$l=`PhysicalMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.diffuseContribution = diffuseColor.rgb * ( 1.0 - metalnessFactor );
material.metalness = metalnessFactor;
vec3 dxy = max( abs( dFdx( nonPerturbedNormal ) ), abs( dFdy( nonPerturbedNormal ) ) );
float geometryRoughness = max( max( dxy.x, dxy.y ), dxy.z );
material.roughness = max( roughnessFactor, 0.045 );
material.roughness += geometryRoughness;
material.roughness = min( material.roughness, 1.0 );
#ifdef USE_DIFFUSE_ROUGHNESS
	float diffuseRoughnessFactor = diffuseRoughness;
	#ifdef USE_DIFFUSE_ROUGHNESSMAP
		diffuseRoughnessFactor *= texture2D( diffuseRoughnessMap, vDiffuseRoughnessMapUv ).r;
	#endif
	material.diffuseRoughness = saturate( diffuseRoughnessFactor );
#endif
#ifdef IOR
	material.ior = ior;
	#ifdef USE_SPECULAR
		float specularIntensityFactor = specularIntensity;
		vec3 specularColorFactor = specularColor;
		#ifdef USE_SPECULAR_COLORMAP
			specularColorFactor *= texture2D( specularColorMap, vSpecularColorMapUv ).rgb;
		#endif
		#ifdef USE_SPECULAR_INTENSITYMAP
			specularIntensityFactor *= texture2D( specularIntensityMap, vSpecularIntensityMapUv ).a;
		#endif
		material.specularF90 = mix( specularIntensityFactor, 1.0, metalnessFactor );
	#else
		float specularIntensityFactor = 1.0;
		vec3 specularColorFactor = vec3( 1.0 );
		material.specularF90 = 1.0;
	#endif
	material.specularColor = min( pow2( ( material.ior - 1.0 ) / ( material.ior + 1.0 ) ) * specularColorFactor, vec3( 1.0 ) ) * specularIntensityFactor;
	material.specularColorBlended = mix( material.specularColor, diffuseColor.rgb, metalnessFactor );
#else
	material.specularColor = vec3( 0.04 );
	material.specularColorBlended = mix( material.specularColor, diffuseColor.rgb, metalnessFactor );
	material.specularF90 = 1.0;
#endif
#ifdef USE_CLEARCOAT
	material.clearcoat = clearcoat;
	material.clearcoatRoughness = clearcoatRoughness;
	material.clearcoatF0 = vec3( 0.04 );
	material.clearcoatF90 = 1.0;
	#ifdef USE_CLEARCOATMAP
		material.clearcoat *= texture2D( clearcoatMap, vClearcoatMapUv ).x;
	#endif
	#ifdef USE_CLEARCOAT_ROUGHNESSMAP
		material.clearcoatRoughness *= texture2D( clearcoatRoughnessMap, vClearcoatRoughnessMapUv ).y;
	#endif
	material.clearcoat = saturate( material.clearcoat );	material.clearcoatRoughness = max( material.clearcoatRoughness, 0.045 );
	material.clearcoatRoughness += geometryRoughness;
	material.clearcoatRoughness = min( material.clearcoatRoughness, 1.0 );
#endif
#ifdef USE_DISPERSION
	material.dispersion = dispersion;
#endif
#ifdef USE_RETROREFLECTION
	material.retroreflectivity = retroreflectivity;
#endif
#ifdef USE_IRIDESCENCE
	material.iridescence = iridescence;
	material.iridescenceIOR = iridescenceIOR;
	#ifdef USE_IRIDESCENCEMAP
		material.iridescence *= texture2D( iridescenceMap, vIridescenceMapUv ).r;
	#endif
	#ifdef USE_IRIDESCENCE_THICKNESSMAP
		material.iridescenceThickness = (iridescenceThicknessMaximum - iridescenceThicknessMinimum) * texture2D( iridescenceThicknessMap, vIridescenceThicknessMapUv ).g + iridescenceThicknessMinimum;
	#else
		material.iridescenceThickness = iridescenceThicknessMaximum;
	#endif
#endif
#ifdef USE_SHEEN
	material.sheenColor = sheenColor;
	#ifdef USE_SHEEN_COLORMAP
		material.sheenColor *= texture2D( sheenColorMap, vSheenColorMapUv ).rgb;
	#endif
	material.sheenRoughness = clamp( sheenRoughness, 0.0001, 1.0 );
	#ifdef USE_SHEEN_ROUGHNESSMAP
		material.sheenRoughness *= texture2D( sheenRoughnessMap, vSheenRoughnessMapUv ).a;
	#endif
#endif
#ifdef USE_ANISOTROPY
	#ifdef USE_ANISOTROPYMAP
		mat2 anisotropyMat = mat2( anisotropyVector.x, anisotropyVector.y, - anisotropyVector.y, anisotropyVector.x );
		vec3 anisotropyPolar = texture2D( anisotropyMap, vAnisotropyMapUv ).rgb;
		vec2 anisotropyV = anisotropyMat * normalize( 2.0 * anisotropyPolar.rg - vec2( 1.0 ) ) * anisotropyPolar.b;
	#else
		vec2 anisotropyV = anisotropyVector;
	#endif
	material.anisotropy = length( anisotropyV );
	if( material.anisotropy == 0.0 ) {
		anisotropyV = vec2( 1.0, 0.0 );
	} else {
		anisotropyV /= material.anisotropy;
		material.anisotropy = saturate( material.anisotropy );
	}
	material.alphaT = mix( pow2( material.roughness ), 1.0, pow2( material.anisotropy ) );
	material.anisotropyT = tbn[ 0 ] * anisotropyV.x + tbn[ 1 ] * anisotropyV.y;
	material.anisotropyB = tbn[ 1 ] * anisotropyV.x - tbn[ 0 ] * anisotropyV.y;
#endif`,t4=`uniform sampler2D dfgLUT;
struct PhysicalMaterial {
	vec3 diffuseColor;
	vec3 diffuseContribution;
	vec3 specularColor;
	vec3 specularColorBlended;
	float roughness;
	float metalness;
	float specularF90;
	float dispersion;
	vec2 dfg;
	vec3 multiScatteringCompensation;
	#ifdef USE_DIFFUSE_ROUGHNESS
		float diffuseRoughness;
	#endif
	#ifdef USE_RETROREFLECTION
		float retroreflectivity;
	#endif
	#ifdef USE_CLEARCOAT
		float clearcoat;
		float clearcoatRoughness;
		vec3 clearcoatF0;
		float clearcoatF90;
	#endif
	#ifdef USE_IRIDESCENCE
		float iridescence;
		float iridescenceIOR;
		float iridescenceThickness;
		vec3 iridescenceFresnel;
		vec3 iridescenceF0Dielectric;
		vec3 iridescenceF0Metallic;
	#endif
	#ifdef USE_SHEEN
		vec3 sheenColor;
		float sheenRoughness;
	#endif
	#ifdef IOR
		float ior;
	#endif
	#ifdef USE_TRANSMISSION
		float transmission;
		float transmissionAlpha;
		float thickness;
		float attenuationDistance;
		vec3 attenuationColor;
	#endif
	#ifdef USE_ANISOTROPY
		float anisotropy;
		float alphaT;
		vec3 anisotropyT;
		vec3 anisotropyB;
	#endif
};
vec3 clearcoatSpecularDirect = vec3( 0.0 );
vec3 clearcoatSpecularIndirect = vec3( 0.0 );
vec3 sheenSpecularDirect = vec3( 0.0 );
vec3 sheenSpecularIndirect = vec3(0.0 );
vec3 Schlick_to_F0( const in vec3 f, const in float f90, const in float dotVH ) {
    float x = clamp( 1.0 - dotVH, 0.0, 1.0 );
    float x2 = x * x;
    float x5 = clamp( x * x2 * x2, 0.0, 0.9999 );
    return ( f - vec3( f90 ) * x5 ) / ( 1.0 - x5 );
}
#ifdef USE_DIFFUSE_ROUGHNESS
	const float EON_EPSILON = 1e-7;
	float FON_DirectionalAlbedo( const in float mu, const in float roughness, const in float A ) {
		float muComp = 1.0 - mu;
		float gOverPi = muComp * ( 0.0571085289 + muComp * ( 0.491881867 + muComp * ( - 0.332181442 + muComp * 0.0714429953 ) ) );
		return A * ( 1.0 + roughness * gOverPi );
	}
	vec3 BRDF_EON( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in vec3 diffuseColor, const in float roughness ) {
		vec3 rho = saturate( diffuseColor );
		if ( roughness <= EON_EPSILON ) return BRDF_Lambert( rho );
		float dotNL = saturate( dot( normal, lightDir ) );
		float dotNV = saturate( dot( normal, viewDir ) );
		float s = dot( lightDir, viewDir ) - dotNL * dotNV;
		float sOverT = ( s > 0.0 ) ? s / max( max( dotNL, dotNV ), EON_EPSILON ) : s;
		float A = 1.0 / ( 1.0 + ( 0.5 - 2.0 / ( 3.0 * PI ) ) * roughness );
		vec3 singleScatter = rho * RECIPROCAL_PI * A * ( 1.0 + roughness * sOverT );
		float averageAlbedo = A * ( 1.0 + ( 2.0 / 3.0 - 28.0 / ( 15.0 * PI ) ) * roughness );
		float albedoV = FON_DirectionalAlbedo( dotNV, roughness, A );
		float albedoL = FON_DirectionalAlbedo( dotNL, roughness, A );
		vec3 rhoMultiScatter = rho * rho * averageAlbedo / max( vec3( EON_EPSILON ), vec3( 1.0 ) - rho * ( 1.0 - averageAlbedo ) );
		vec3 multiScatter = rhoMultiScatter * RECIPROCAL_PI
			* max( EON_EPSILON, 1.0 - albedoV )
			* max( EON_EPSILON, 1.0 - albedoL )
			/ max( EON_EPSILON, 1.0 - averageAlbedo );
		return singleScatter + multiScatter;
	}
	vec3 EON_DirectionalAlbedo( const in vec3 diffuseColor, const in float roughness, const in float dotNV ) {
		vec3 rho = saturate( diffuseColor );
		if ( roughness <= EON_EPSILON ) return rho;
		float A = 1.0 / ( 1.0 + ( 0.5 - 2.0 / ( 3.0 * PI ) ) * roughness );
		float directionalAlbedo = FON_DirectionalAlbedo( dotNV, roughness, A );
		float averageAlbedo = A * ( 1.0 + ( 2.0 / 3.0 - 28.0 / ( 15.0 * PI ) ) * roughness );
		vec3 rhoMultiScatter = rho * rho * averageAlbedo / max( vec3( EON_EPSILON ), vec3( 1.0 ) - rho * ( 1.0 - averageAlbedo ) );
		return rho * directionalAlbedo + rhoMultiScatter * ( 1.0 - directionalAlbedo );
	}
#endif
float V_GGX_SmithCorrelated( const in float alpha, const in float dotNL, const in float dotNV ) {
	float a2 = pow2( alpha );
	float gv = dotNL * sqrt( a2 + ( 1.0 - a2 ) * pow2( dotNV ) );
	float gl = dotNV * sqrt( a2 + ( 1.0 - a2 ) * pow2( dotNL ) );
	return 0.5 / max( gv + gl, EPSILON );
}
float D_GGX( const in float alpha, const in float dotNH ) {
	float a2 = pow2( alpha );
	float denom = pow2( dotNH ) * ( a2 - 1.0 ) + 1.0;
	return RECIPROCAL_PI * a2 / pow2( denom );
}
#ifdef USE_ANISOTROPY
	float V_GGX_SmithCorrelated_Anisotropic( const in float alphaT, const in float alphaB, const in float dotTV, const in float dotBV, const in float dotTL, const in float dotBL, const in float dotNV, const in float dotNL ) {
		float gv = dotNL * length( vec3( alphaT * dotTV, alphaB * dotBV, dotNV ) );
		float gl = dotNV * length( vec3( alphaT * dotTL, alphaB * dotBL, dotNL ) );
		return 0.5 / max( gv + gl, EPSILON );
	}
	float D_GGX_Anisotropic( const in float alphaT, const in float alphaB, const in float dotNH, const in float dotTH, const in float dotBH ) {
		float a2 = alphaT * alphaB;
		highp vec3 v = vec3( alphaB * dotTH, alphaT * dotBH, a2 * dotNH );
		highp float v2 = dot( v, v );
		float w2 = a2 / v2;
		return RECIPROCAL_PI * a2 * pow2 ( w2 );
	}
#endif
#ifdef USE_CLEARCOAT
	vec3 BRDF_GGX_Clearcoat( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in PhysicalMaterial material) {
		vec3 f0 = material.clearcoatF0;
		float f90 = material.clearcoatF90;
		float roughness = max( material.clearcoatRoughness, 0.045 );
		float alpha = pow2( roughness );
		vec3 halfDir = normalize( lightDir + viewDir );
		float dotNL = saturate( dot( normal, lightDir ) );
		float dotNV = saturate( dot( normal, viewDir ) );
		float dotNH = saturate( dot( normal, halfDir ) );
		float dotVH = saturate( dot( viewDir, halfDir ) );
		vec3 F = F_Schlick( f0, f90, dotVH );
		float V = V_GGX_SmithCorrelated( alpha, dotNL, dotNV );
		float D = D_GGX( alpha, dotNH );
		return F * ( V * D );
	}
#endif
vec3 BRDF_GGX( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in PhysicalMaterial material ) {
	vec3 f0 = material.specularColorBlended;
	float f90 = material.specularF90;
	float roughness = max( material.roughness, 0.045 );
	float alpha = pow2( roughness );
	vec3 halfDir = normalize( lightDir + viewDir );
	float dotNL = saturate( dot( normal, lightDir ) );
	float dotNV = saturate( dot( normal, viewDir ) );
	float dotNH = saturate( dot( normal, halfDir ) );
	float dotVH = saturate( dot( viewDir, halfDir ) );
	vec3 F = F_Schlick( f0, f90, dotVH );
	#ifdef USE_IRIDESCENCE
		F = mix( F, material.iridescenceFresnel, material.iridescence );
	#endif
	#ifdef USE_ANISOTROPY
		float dotTL = dot( material.anisotropyT, lightDir );
		float dotTV = dot( material.anisotropyT, viewDir );
		float dotTH = dot( material.anisotropyT, halfDir );
		float dotBL = dot( material.anisotropyB, lightDir );
		float dotBV = dot( material.anisotropyB, viewDir );
		float dotBH = dot( material.anisotropyB, halfDir );
		float alphaT = max( material.alphaT, alpha );
		float V = V_GGX_SmithCorrelated_Anisotropic( alphaT, alpha, dotTV, dotBV, dotTL, dotBL, dotNV, dotNL );
		float D = D_GGX_Anisotropic( alphaT, alpha, dotNH, dotTH, dotBH );
	#else
		float V = V_GGX_SmithCorrelated( alpha, dotNL, dotNV );
		float D = D_GGX( alpha, dotNH );
	#endif
	return F * ( V * D );
}
vec2 LTC_Uv( const in vec3 N, const in vec3 V, const in float roughness ) {
	const float LUT_SIZE = 64.0;
	const float LUT_SCALE = ( LUT_SIZE - 1.0 ) / LUT_SIZE;
	const float LUT_BIAS = 0.5 / LUT_SIZE;
	float dotNV = saturate( dot( N, V ) );
	vec2 uv = vec2( roughness, sqrt( 1.0 - dotNV ) );
	uv = uv * LUT_SCALE + LUT_BIAS;
	return uv;
}
float LTC_ClippedSphereFormFactor( const in vec3 f ) {
	float l = length( f );
	return max( ( l * l + f.z ) / ( l + 1.0 ), 0.0 );
}
vec3 LTC_EdgeVectorFormFactor( const in vec3 v1, const in vec3 v2 ) {
	float x = dot( v1, v2 );
	float y = abs( x );
	float a = 0.8543985 + ( 0.4965155 + 0.0145206 * y ) * y;
	float b = 3.4175940 + ( 4.1616724 + y ) * y;
	float v = a / b;
	float theta_sintheta = ( x > 0.0 ) ? v : 0.5 * inversesqrt( max( 1.0 - x * x, 1e-7 ) ) - v;
	return cross( v1, v2 ) * theta_sintheta;
}
vec3 LTC_Evaluate( const in vec3 N, const in vec3 V, const in vec3 P, const in mat3 mInv, const in vec3 rectCoords[ 4 ] ) {
	vec3 v1 = rectCoords[ 1 ] - rectCoords[ 0 ];
	vec3 v2 = rectCoords[ 3 ] - rectCoords[ 0 ];
	vec3 lightNormal = cross( v1, v2 );
	if( dot( lightNormal, P - rectCoords[ 0 ] ) < 0.0 ) return vec3( 0.0 );
	vec3 T1, T2;
	T1 = normalize( V - N * dot( V, N ) );
	T2 = - cross( N, T1 );
	mat3 mat = mInv * transpose( mat3( T1, T2, N ) );
	vec3 coords[ 4 ];
	coords[ 0 ] = mat * ( rectCoords[ 0 ] - P );
	coords[ 1 ] = mat * ( rectCoords[ 1 ] - P );
	coords[ 2 ] = mat * ( rectCoords[ 2 ] - P );
	coords[ 3 ] = mat * ( rectCoords[ 3 ] - P );
	coords[ 0 ] = normalize( coords[ 0 ] );
	coords[ 1 ] = normalize( coords[ 1 ] );
	coords[ 2 ] = normalize( coords[ 2 ] );
	coords[ 3 ] = normalize( coords[ 3 ] );
	vec3 vectorFormFactor = vec3( 0.0 );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 0 ], coords[ 1 ] );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 1 ], coords[ 2 ] );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 2 ], coords[ 3 ] );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 3 ], coords[ 0 ] );
	float result = LTC_ClippedSphereFormFactor( vectorFormFactor );
	return vec3( result );
}
#if defined( USE_SHEEN )
float D_Charlie( float roughness, float dotNH ) {
	float alpha = pow2( roughness );
	float invAlpha = 1.0 / alpha;
	float cos2h = dotNH * dotNH;
	float sin2h = max( 1.0 - cos2h, 0.0078125 );
	return ( 2.0 + invAlpha ) * pow( sin2h, invAlpha * 0.5 ) / ( 2.0 * PI );
}
float V_Neubelt( float dotNV, float dotNL ) {
	return saturate( 1.0 / ( 4.0 * ( dotNL + dotNV - dotNL * dotNV ) ) );
}
vec3 BRDF_Sheen( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, vec3 sheenColor, const in float sheenRoughness ) {
	vec3 halfDir = normalize( lightDir + viewDir );
	float dotNL = saturate( dot( normal, lightDir ) );
	float dotNV = saturate( dot( normal, viewDir ) );
	float dotNH = saturate( dot( normal, halfDir ) );
	float D = D_Charlie( sheenRoughness, dotNH );
	float V = V_Neubelt( dotNV, dotNL );
	return sheenColor * ( D * V );
}
#endif
float IBLSheenBRDF( const in vec3 normal, const in vec3 viewDir, const in float roughness ) {
	float dotNV = saturate( dot( normal, viewDir ) );
	float r2 = roughness * roughness;
	float rInv = 1.0 / ( roughness + 0.1 );
	float a = -1.9362 + 1.0678 * roughness + 0.4573 * r2 - 0.8469 * rInv;
	float b = -0.6014 + 0.5538 * roughness - 0.4670 * r2 - 0.1255 * rInv;
	float DG = exp( a * dotNV + b );
	return saturate( DG );
}
vec3 EnvironmentBRDF( const in vec3 normal, const in vec3 viewDir, const in vec3 specularColor, const in float specularF90, const in float roughness ) {
	float dotNV = saturate( dot( normal, viewDir ) );
	vec2 fab = texture2D( dfgLUT, vec2( roughness, dotNV ) ).rg;
	return specularColor * fab.x + specularF90 * fab.y;
}
#ifdef USE_IRIDESCENCE
void computeMultiscatteringIridescence( const in vec2 fab, const in vec3 specularColor, const in float specularF90, const in float iridescence, const in vec3 iridescenceF0, inout vec3 singleScatter, inout vec3 multiScatter ) {
#else
void computeMultiscattering( const in vec2 fab, const in vec3 specularColor, const in float specularF90, inout vec3 singleScatter, inout vec3 multiScatter ) {
#endif
	#ifdef USE_IRIDESCENCE
		vec3 Fr = mix( specularColor, iridescenceF0, iridescence );
	#else
		vec3 Fr = specularColor;
	#endif
	vec3 FssEss = Fr * fab.x + specularF90 * fab.y;
	float Ess = fab.x + fab.y;
	float Ems = 1.0 - Ess;
	vec3 Favg = Fr + ( 1.0 - Fr ) * 0.047619;	vec3 Fms = FssEss * Favg / ( 1.0 - Ems * Favg );
	singleScatter += FssEss;
	multiScatter += Fms * Ems;
}
#if NUM_RECT_AREA_LIGHTS > 0
	void RE_Direct_RectArea_Physical( const in RectAreaLight rectAreaLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
		vec3 normal = geometryNormal;
		vec3 viewDir = geometryViewDir;
		vec3 position = geometryPosition;
		vec3 lightPos = rectAreaLight.position;
		vec3 halfWidth = rectAreaLight.halfWidth;
		vec3 halfHeight = rectAreaLight.halfHeight;
		vec3 lightColor = rectAreaLight.color;
		float roughness = material.roughness;
		vec3 rectCoords[ 4 ];
		rectCoords[ 0 ] = lightPos + halfWidth - halfHeight;		rectCoords[ 1 ] = lightPos - halfWidth - halfHeight;
		rectCoords[ 2 ] = lightPos - halfWidth + halfHeight;
		rectCoords[ 3 ] = lightPos + halfWidth + halfHeight;
		vec2 uv = LTC_Uv( normal, viewDir, roughness );
		vec4 t1 = texture2D( ltc_1, uv );
		vec4 t2 = texture2D( ltc_2, uv );
		mat3 mInv = mat3(
			vec3( t1.x, 0, t1.y ),
			vec3(    0, 1,    0 ),
			vec3( t1.z, 0, t1.w )
		);
		vec3 fresnel = ( material.specularColorBlended * t2.x + ( material.specularF90 - material.specularColorBlended ) * t2.y );
		reflectedLight.directSpecular += lightColor * fresnel * LTC_Evaluate( normal, viewDir, position, mInv, rectCoords );
		reflectedLight.directDiffuse += lightColor * material.diffuseContribution * LTC_Evaluate( normal, viewDir, position, mat3( 1.0 ), rectCoords );
		#ifdef USE_CLEARCOAT
			vec3 Ncc = geometryClearcoatNormal;
			vec2 uvClearcoat = LTC_Uv( Ncc, viewDir, material.clearcoatRoughness );
			vec4 t1Clearcoat = texture2D( ltc_1, uvClearcoat );
			vec4 t2Clearcoat = texture2D( ltc_2, uvClearcoat );
			mat3 mInvClearcoat = mat3(
				vec3( t1Clearcoat.x, 0, t1Clearcoat.y ),
				vec3(             0, 1,             0 ),
				vec3( t1Clearcoat.z, 0, t1Clearcoat.w )
			);
			vec3 fresnelClearcoat = material.clearcoatF0 * t2Clearcoat.x + ( material.clearcoatF90 - material.clearcoatF0 ) * t2Clearcoat.y;
			clearcoatSpecularDirect += lightColor * fresnelClearcoat * LTC_Evaluate( Ncc, viewDir, position, mInvClearcoat, rectCoords );
		#endif
	}
#endif
void RE_Direct_Physical( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	float dotNL = saturate( dot( geometryNormal, directLight.direction ) );
	vec3 irradiance = dotNL * directLight.color;
	#ifdef USE_CLEARCOAT
		float dotNLcc = saturate( dot( geometryClearcoatNormal, directLight.direction ) );
		vec3 ccIrradiance = dotNLcc * directLight.color;
		clearcoatSpecularDirect += ccIrradiance * BRDF_GGX_Clearcoat( directLight.direction, geometryViewDir, geometryClearcoatNormal, material );
	#endif
	#ifdef USE_SHEEN
 
 		sheenSpecularDirect += irradiance * BRDF_Sheen( directLight.direction, geometryViewDir, geometryNormal, material.sheenColor, material.sheenRoughness );
 
 		float sheenAlbedoV = IBLSheenBRDF( geometryNormal, geometryViewDir, material.sheenRoughness );
 		float sheenAlbedoL = IBLSheenBRDF( geometryNormal, directLight.direction, material.sheenRoughness );
 
 		float sheenEnergyComp = 1.0 - max3( material.sheenColor ) * max( sheenAlbedoV, sheenAlbedoL );
 
 		irradiance *= sheenEnergyComp;
 
 	#endif
	vec3 specularBRDF = BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );
	#ifdef USE_RETROREFLECTION
		vec3 retroViewDir = reflect( - geometryViewDir, geometryNormal );
		vec3 retroSpecularBRDF = BRDF_GGX( directLight.direction, retroViewDir, geometryNormal, material );
		specularBRDF = mix( specularBRDF, retroSpecularBRDF, saturate( material.retroreflectivity ) );
	#endif
	reflectedLight.directSpecular += irradiance * specularBRDF * material.multiScatteringCompensation;
	vec3 halfDir = normalize( directLight.direction + geometryViewDir );
	float dotVH = saturate( dot( geometryViewDir, halfDir ) );
	vec3 F = F_Schlick( material.specularColor, material.specularF90, dotVH );
	#ifdef USE_RETROREFLECTION
		vec3 retroHalfDir = normalize( directLight.direction + retroViewDir );
		float dotRetroVH = saturate( dot( retroViewDir, retroHalfDir ) );
		vec3 retroF = F_Schlick( material.specularColor, material.specularF90, dotRetroVH );
		F = mix( F, retroF, saturate( material.retroreflectivity ) );
	#endif
	#ifdef USE_DIFFUSE_ROUGHNESS
		vec3 diffuseBRDF = BRDF_EON( directLight.direction, geometryViewDir, geometryNormal, material.diffuseColor, material.diffuseRoughness ) * ( 1.0 - material.metalness );
	#else
		vec3 diffuseBRDF = BRDF_Lambert( material.diffuseContribution );
	#endif
	reflectedLight.directDiffuse += irradiance * diffuseBRDF * ( 1.0 - F );
}
void RE_IndirectDiffuse_Physical( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	vec3 singleScattering = vec3( 0.0 );
	vec3 multiScattering = vec3( 0.0 );
	#ifdef USE_IRIDESCENCE
		computeMultiscatteringIridescence( material.dfg, material.specularColor, material.specularF90, material.iridescence, material.iridescenceF0Dielectric, singleScattering, multiScattering );
	#else
		computeMultiscattering( material.dfg, material.specularColor, material.specularF90, singleScattering, multiScattering );
	#endif
	#ifdef USE_DIFFUSE_ROUGHNESS
		float dotNV = saturate( dot( geometryNormal, geometryViewDir ) );
		vec3 diffuseAlbedo = EON_DirectionalAlbedo( material.diffuseColor, material.diffuseRoughness, dotNV ) * ( 1.0 - material.metalness );
		vec3 diffuse = irradiance * RECIPROCAL_PI * diffuseAlbedo * ( 1.0 - singleScattering - multiScattering );
	#else
		vec3 diffuse = irradiance * BRDF_Lambert( material.diffuseContribution ) * ( 1.0 - singleScattering - multiScattering );
	#endif
	#ifdef USE_SHEEN
		float sheenAlbedo = IBLSheenBRDF( geometryNormal, geometryViewDir, material.sheenRoughness );
		sheenSpecularIndirect += irradiance * material.sheenColor * sheenAlbedo * RECIPROCAL_PI;
		float sheenEnergyComp = 1.0 - max3( material.sheenColor ) * sheenAlbedo;
		diffuse *= sheenEnergyComp;
	#endif
	reflectedLight.indirectDiffuse += diffuse;
}
void RE_IndirectSpecular_Physical( const in vec3 radiance, const in vec3 irradiance, const in vec3 clearcoatRadiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight) {
	#ifdef USE_CLEARCOAT
		clearcoatSpecularIndirect += clearcoatRadiance * EnvironmentBRDF( geometryClearcoatNormal, geometryViewDir, material.clearcoatF0, material.clearcoatF90, material.clearcoatRoughness );
	#endif
	#ifdef USE_SHEEN
		sheenSpecularIndirect += irradiance * material.sheenColor * IBLSheenBRDF( geometryNormal, geometryViewDir, material.sheenRoughness ) * RECIPROCAL_PI;
 	#endif
	vec3 singleScatteringDielectric = vec3( 0.0 );
	vec3 multiScatteringDielectric = vec3( 0.0 );
	vec3 singleScatteringMetallic = vec3( 0.0 );
	vec3 multiScatteringMetallic = vec3( 0.0 );
	#ifdef USE_IRIDESCENCE
		computeMultiscatteringIridescence( material.dfg, material.specularColor, material.specularF90, material.iridescence, material.iridescenceF0Dielectric, singleScatteringDielectric, multiScatteringDielectric );
		computeMultiscatteringIridescence( material.dfg, material.diffuseColor, material.specularF90, material.iridescence, material.iridescenceF0Metallic, singleScatteringMetallic, multiScatteringMetallic );
	#else
		computeMultiscattering( material.dfg, material.specularColor, material.specularF90, singleScatteringDielectric, multiScatteringDielectric );
		computeMultiscattering( material.dfg, material.diffuseColor, material.specularF90, singleScatteringMetallic, multiScatteringMetallic );
	#endif
	vec3 singleScattering = mix( singleScatteringDielectric, singleScatteringMetallic, material.metalness );
	vec3 multiScattering = mix( multiScatteringDielectric, multiScatteringMetallic, material.metalness );
	vec3 totalScatteringDielectric = singleScatteringDielectric + multiScatteringDielectric;
	#ifdef USE_DIFFUSE_ROUGHNESS
		float dotNV = saturate( dot( geometryNormal, geometryViewDir ) );
		vec3 diffuse = EON_DirectionalAlbedo( material.diffuseColor, material.diffuseRoughness, dotNV ) * ( 1.0 - material.metalness ) * ( 1.0 - totalScatteringDielectric );
	#else
		vec3 diffuse = material.diffuseContribution * ( 1.0 - totalScatteringDielectric );
	#endif
	vec3 cosineWeightedIrradiance = irradiance * RECIPROCAL_PI;
	vec3 indirectSpecular = radiance * singleScattering;
	indirectSpecular += multiScattering * cosineWeightedIrradiance;
	vec3 indirectDiffuse = diffuse * cosineWeightedIrradiance;
	#ifdef USE_SHEEN
		float sheenAlbedo = IBLSheenBRDF( geometryNormal, geometryViewDir, material.sheenRoughness );
		float sheenEnergyComp = 1.0 - max3( material.sheenColor ) * sheenAlbedo;
		indirectSpecular *= sheenEnergyComp;
		indirectDiffuse *= sheenEnergyComp;
	#endif
	reflectedLight.indirectSpecular += indirectSpecular;
	reflectedLight.indirectDiffuse += indirectDiffuse;
}
#define RE_Direct				RE_Direct_Physical
#define RE_Direct_RectArea		RE_Direct_RectArea_Physical
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Physical
#define RE_IndirectSpecular		RE_IndirectSpecular_Physical
float computeSpecularOcclusion( const in float dotNV, const in float ambientOcclusion, const in float roughness ) {
	return saturate( pow( dotNV + ambientOcclusion, exp2( - 16.0 * roughness - 1.0 ) ) - 1.0 + ambientOcclusion );
}`,e4=`
vec3 geometryPosition = - vViewPosition;
vec3 geometryNormal = normal;
vec3 geometryViewDir = ( isOrthographic ) ? vec3( 0, 0, 1 ) : normalize( vViewPosition );
vec3 geometryClearcoatNormal = vec3( 0.0 );
#ifdef USE_CLEARCOAT
	geometryClearcoatNormal = clearcoatNormal;
#endif
#ifdef USE_IRIDESCENCE
	float dotNVi = saturate( dot( normal, geometryViewDir ) );
	if ( material.iridescenceThickness == 0.0 ) {
		material.iridescence = 0.0;
	} else {
		material.iridescence = saturate( material.iridescence );
	}
	if ( material.iridescence > 0.0 ) {
		vec3 iridescenceFresnelDielectric = evalIridescence( 1.0, material.iridescenceIOR, dotNVi, material.iridescenceThickness, material.specularColor );
		vec3 iridescenceFresnelMetallic = evalIridescence( 1.0, material.iridescenceIOR, dotNVi, material.iridescenceThickness, material.diffuseColor );
		material.iridescenceFresnel = mix( iridescenceFresnelDielectric, iridescenceFresnelMetallic, material.metalness );
		material.iridescenceF0Dielectric = Schlick_to_F0( iridescenceFresnelDielectric, 1.0, dotNVi );
		material.iridescenceF0Metallic = Schlick_to_F0( iridescenceFresnelMetallic, 1.0, dotNVi );
	}
#endif
#ifdef STANDARD
	float dotNVms = saturate( dot( geometryNormal, geometryViewDir ) );
	material.dfg = texture2D( dfgLUT, vec2( material.roughness, dotNVms ) ).rg;
	#if ( NUM_SUN_LIGHTS > 0 || NUM_DIR_LIGHTS > 0 || NUM_POINT_LIGHTS > 0 || NUM_SPOT_LIGHTS > 0 )
		float EssMs = material.dfg.x + material.dfg.y;
		material.multiScatteringCompensation = 1.0 + material.specularColorBlended * ( 1.0 / EssMs - 1.0 );
	#endif
#endif
IncidentLight directLight;
#if ( NUM_POINT_LIGHTS > 0 ) && defined( RE_Direct )
	PointLight pointLight;
	#if defined( USE_SHADOWMAP ) && NUM_POINT_LIGHT_SHADOWS > 0
	PointLightShadow pointLightShadow;
	#endif
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_POINT_LIGHTS; i ++ ) {
		pointLight = pointLights[ i ];
		getPointLightInfo( pointLight, geometryPosition, directLight );
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_POINT_LIGHT_SHADOWS ) && ( defined( SHADOWMAP_TYPE_PCF ) || defined( SHADOWMAP_TYPE_BASIC ) )
		pointLightShadow = pointLightShadows[ i ];
		directLight.color *= ( directLight.visible && receiveShadow ) ? getPointShadow( pointShadowMap[ i ], pointLightShadow.shadowMapSize, pointLightShadow.shadowIntensity, pointLightShadow.shadowBias, pointLightShadow.shadowRadius, vPointShadowCoord[ i ], pointLightShadow.shadowCameraNear, pointLightShadow.shadowCameraFar ) : 1.0;
		#endif
		RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if ( NUM_SPOT_LIGHTS > 0 ) && defined( RE_Direct )
	SpotLight spotLight;
	vec4 spotColor;
	vec3 spotLightCoord;
	bool inSpotLightMap;
	#if defined( USE_SHADOWMAP ) && NUM_SPOT_LIGHT_SHADOWS > 0
	SpotLightShadow spotLightShadow;
	#endif
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_SPOT_LIGHTS; i ++ ) {
		spotLight = spotLights[ i ];
		getSpotLightInfo( spotLight, geometryPosition, directLight );
		#if ( UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS )
		#define SPOT_LIGHT_MAP_INDEX UNROLLED_LOOP_INDEX
		#elif ( UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS )
		#define SPOT_LIGHT_MAP_INDEX NUM_SPOT_LIGHT_MAPS
		#else
		#define SPOT_LIGHT_MAP_INDEX ( UNROLLED_LOOP_INDEX - NUM_SPOT_LIGHT_SHADOWS + NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS )
		#endif
		#if ( SPOT_LIGHT_MAP_INDEX < NUM_SPOT_LIGHT_MAPS )
			spotLightCoord = vSpotLightCoord[ i ].xyz / vSpotLightCoord[ i ].w;
			inSpotLightMap = all( lessThan( abs( spotLightCoord * 2. - 1. ), vec3( 1.0 ) ) );
			spotColor = texture2D( spotLightMap[ SPOT_LIGHT_MAP_INDEX ], spotLightCoord.xy );
			directLight.color = inSpotLightMap ? directLight.color * spotColor.rgb : directLight.color;
		#endif
		#undef SPOT_LIGHT_MAP_INDEX
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS )
		spotLightShadow = spotLightShadows[ i ];
		directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( spotShadowMap[ i ], spotLightShadow.shadowMapSize, spotLightShadow.shadowIntensity, spotLightShadow.shadowBias, spotLightShadow.shadowRadius, vSpotLightCoord[ i ] ) : 1.0;
		#endif
		RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if ( NUM_SUN_LIGHTS > 0 ) && defined( RE_Direct )
	SunLight sunLight;
	#if defined( USE_SHADOWMAP ) && NUM_SUN_LIGHT_SHADOWS > 0
	SunLightShadow sunLightShadow;
	#endif
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_SUN_LIGHTS; i ++ ) {
		sunLight = sunLights[ i ];
		getSunLightInfo( sunLight, directLight );
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_SUN_LIGHT_SHADOWS )
		sunLightShadow = sunLightShadows[ i ];
		directLight.color *= ( directLight.visible && receiveShadow ) ? getSunShadow( sunShadowMap[ i ], sunLightShadow, UNROLLED_LOOP_INDEX ) : 1.0;
		#endif
		RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )
	DirectionalLight directionalLight;
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	DirectionalLightShadow directionalLightShadow;
	#endif
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_DIR_LIGHTS; i ++ ) {
		directionalLight = directionalLights[ i ];
		getDirectionalLightInfo( directionalLight, directLight );
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_DIR_LIGHT_SHADOWS )
		directionalLightShadow = directionalLightShadows[ i ];
		directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( directionalShadowMap[ i ], directionalLightShadow.shadowMapSize, directionalLightShadow.shadowIntensity, directionalLightShadow.shadowBias, directionalLightShadow.shadowRadius, vDirectionalShadowCoord[ i ] ) : 1.0;
		#endif
		RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if ( NUM_RECT_AREA_LIGHTS > 0 ) && defined( RE_Direct_RectArea )
	RectAreaLight rectAreaLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_RECT_AREA_LIGHTS; i ++ ) {
		rectAreaLight = rectAreaLights[ i ];
		RE_Direct_RectArea( rectAreaLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if defined( RE_IndirectDiffuse )
	vec3 iblIrradiance = vec3( 0.0 );
	vec3 irradiance = getAmbientLightIrradiance( ambientLightColor );
	#if defined( USE_LIGHT_PROBES )
		irradiance += getLightProbeIrradiance( lightProbe, geometryNormal );
	#endif
	#if ( NUM_HEMI_LIGHTS > 0 )
		#pragma unroll_loop_start
		for ( int i = 0; i < NUM_HEMI_LIGHTS; i ++ ) {
			irradiance += getHemisphereLightIrradiance( hemisphereLights[ i ], geometryNormal );
		}
		#pragma unroll_loop_end
	#endif
	#if NUM_LIGHT_PROBE_GRIDS > 0
		vec3 probeWorldPos = ( ( vec4( geometryPosition, 1.0 ) - viewMatrix[ 3 ] ) * viewMatrix ).xyz;
		vec3 probeWorldNormal = transformNormalByInverseViewMatrix( geometryNormal, viewMatrix );
		int probeGrid = - 1;
		#pragma unroll_loop_start
		for ( int i = 0; i < NUM_LIGHT_PROBE_GRIDS; i ++ ) {
			if ( isInsideLightProbeGrid( probeWorldPos, probeWorldNormal, probesMin[ i ], probesMax[ i ], probesResolution[ i ] ) ) probeGrid = UNROLLED_LOOP_INDEX;
		}
		#pragma unroll_loop_end
		#pragma unroll_loop_start
		for ( int i = 0; i < NUM_LIGHT_PROBE_GRIDS; i ++ ) {
			if ( probeGrid == UNROLLED_LOOP_INDEX ) irradiance += getLightProbeGridIrradiance( probesSH[ i ], probesMin[ i ], probesMax[ i ], probesResolution[ i ], probeWorldPos, probeWorldNormal );
		}
		#pragma unroll_loop_end
	#endif
#endif
#if defined( RE_IndirectSpecular )
	vec3 radiance = vec3( 0.0 );
	vec3 clearcoatRadiance = vec3( 0.0 );
#endif`,n4=`#if defined( RE_IndirectDiffuse )
	#ifdef USE_LIGHTMAP
		vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );
		vec3 lightMapIrradiance = lightMapTexel.rgb * lightMapIntensity;
		irradiance += lightMapIrradiance;
	#endif
	#if defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_PMREM )
		#if defined( STANDARD ) || defined( LAMBERT ) || defined( PHONG )
			iblIrradiance += getIBLIrradiance( geometryNormal );
		#endif
	#endif
#endif
#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
	#ifdef USE_ANISOTROPY
		vec3 iblRadiance = getIBLAnisotropyRadiance( geometryViewDir, geometryNormal, material.roughness, material.anisotropyB, material.anisotropy );
	#else
		vec3 iblRadiance = getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );
	#endif
	#ifdef USE_RETROREFLECTION
		#ifdef USE_ANISOTROPY
			vec3 retroIBLRadiance = getIBLAnisotropyRetroRadiance( geometryViewDir, geometryNormal, material.roughness, material.anisotropyB, material.anisotropy );
		#else
			vec3 retroIBLRadiance = getIBLRetroRadiance( geometryViewDir, geometryNormal, material.roughness );
		#endif
		iblRadiance = mix( iblRadiance, retroIBLRadiance, saturate( material.retroreflectivity ) );
	#endif
	radiance += iblRadiance;
	#ifdef USE_CLEARCOAT
		clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness );
	#endif
#endif`,i4=`#if defined( RE_IndirectDiffuse )
	#if defined( LAMBERT ) || defined( PHONG )
		irradiance += iblIrradiance;
	#endif
	RE_IndirectDiffuse( irradiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif
#if defined( RE_IndirectSpecular )
	RE_IndirectSpecular( radiance, iblIrradiance, clearcoatRadiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif`,s4=`#if NUM_LIGHT_PROBE_GRIDS > 0
uniform highp sampler3D probesSH[ NUM_LIGHT_PROBE_GRIDS ];
uniform vec3 probesMin[ NUM_LIGHT_PROBE_GRIDS ];
uniform vec3 probesMax[ NUM_LIGHT_PROBE_GRIDS ];
uniform vec3 probesResolution[ NUM_LIGHT_PROBE_GRIDS ];
bool isInsideLightProbeGrid( vec3 worldPos, vec3 worldNormal, vec3 probesMin, vec3 probesMax, vec3 probesResolution ) {
	vec3 spacing = ( probesMax - probesMin ) / probesResolution;
	vec3 samplePos = worldPos + worldNormal * spacing * 0.5;
	vec3 margin = spacing * 0.01;
	return all( greaterThanEqual( samplePos, probesMin - margin ) ) && all( lessThanEqual( samplePos, probesMax + margin ) );
}
vec3 getLightProbeGridIrradiance( highp sampler3D probesSH, vec3 probesMin, vec3 probesMax, vec3 probesResolution, vec3 worldPos, vec3 worldNormal ) {
	vec3 res = probesResolution;
	vec3 gridRange = probesMax - probesMin;
	vec3 probeSpacing = gridRange / res;
	vec3 samplePos = worldPos + worldNormal * probeSpacing * 0.5;
	vec3 uvw = clamp( ( samplePos - probesMin ) / gridRange, 0.5 / res, 1.0 - 0.5 / res );
	float nz          = res.z;
	float paddedSlices = nz + 2.0;
	float atlasDepth  = 7.0 * paddedSlices;
	float uvZBase     = uvw.z * nz + 1.0;
	vec4 s0 = texture( probesSH, vec3( uvw.xy, ( uvZBase                       ) / atlasDepth ) );
	vec4 s1 = texture( probesSH, vec3( uvw.xy, ( uvZBase +       paddedSlices   ) / atlasDepth ) );
	vec4 s2 = texture( probesSH, vec3( uvw.xy, ( uvZBase + 2.0 * paddedSlices   ) / atlasDepth ) );
	vec4 s3 = texture( probesSH, vec3( uvw.xy, ( uvZBase + 3.0 * paddedSlices   ) / atlasDepth ) );
	vec4 s4 = texture( probesSH, vec3( uvw.xy, ( uvZBase + 4.0 * paddedSlices   ) / atlasDepth ) );
	vec4 s5 = texture( probesSH, vec3( uvw.xy, ( uvZBase + 5.0 * paddedSlices   ) / atlasDepth ) );
	vec4 s6 = texture( probesSH, vec3( uvw.xy, ( uvZBase + 6.0 * paddedSlices   ) / atlasDepth ) );
	vec3 c0 = s0.xyz;
	vec3 c1 = vec3( s0.w, s1.xy );
	vec3 c2 = vec3( s1.zw, s2.x );
	vec3 c3 = s2.yzw;
	vec3 c4 = s3.xyz;
	vec3 c5 = vec3( s3.w, s4.xy );
	vec3 c6 = vec3( s4.zw, s5.x );
	vec3 c7 = s5.yzw;
	vec3 c8 = s6.xyz;
	float x = worldNormal.x, y = worldNormal.y, z = worldNormal.z;
	vec3 result = c0 * 0.886227;
	result += c1 * 2.0 * 0.511664 * y;
	result += c2 * 2.0 * 0.511664 * z;
	result += c3 * 2.0 * 0.511664 * x;
	result += c4 * 2.0 * 0.429043 * x * y;
	result += c5 * 2.0 * 0.429043 * y * z;
	result += c6 * ( 0.743125 * z * z - 0.247708 );
	result += c7 * 2.0 * 0.429043 * x * z;
	result += c8 * 0.429043 * ( x * x - y * y );
	return max( result, vec3( 0.0 ) );
}
#endif`,a4=`#if defined( USE_LOGARITHMIC_DEPTH_BUFFER )
	gl_FragDepth = vIsPerspective == 0.0 ? gl_FragCoord.z : log2( vFragDepth ) * logDepthBufFC * 0.5;
#endif`,r4=`#if defined( USE_LOGARITHMIC_DEPTH_BUFFER )
	uniform float logDepthBufFC;
	varying float vFragDepth;
	varying float vIsPerspective;
#endif`,o4=`#ifdef USE_LOGARITHMIC_DEPTH_BUFFER
	varying float vFragDepth;
	varying float vIsPerspective;
#endif`,l4=`#ifdef USE_LOGARITHMIC_DEPTH_BUFFER
	vFragDepth = 1.0 + gl_Position.w;
	vIsPerspective = float( isPerspectiveMatrix( projectionMatrix ) );
#endif`,d4=`#ifdef USE_MAP
	vec4 sampledDiffuseColor = texture2D( map, vMapUv );
	#ifdef DECODE_VIDEO_TEXTURE
		sampledDiffuseColor = sRGBTransferEOTF( sampledDiffuseColor );
	#endif
	diffuseColor *= sampledDiffuseColor;
#endif`,h4=`#ifdef USE_MAP
	uniform sampler2D map;
#endif`,c4=`#if defined( USE_MAP ) || defined( USE_ALPHAMAP )
	#if defined( USE_POINTS_UV )
		vec2 uv = vUv;
	#else
		vec2 uv = ( uvTransform * vec3( gl_PointCoord.x, 1.0 - gl_PointCoord.y, 1 ) ).xy;
	#endif
#endif
#ifdef USE_MAP
	diffuseColor *= texture2D( map, uv );
#endif
#ifdef USE_ALPHAMAP
	diffuseColor.a *= texture2D( alphaMap, uv ).g;
#endif`,u4=`#if defined( USE_POINTS_UV )
	varying vec2 vUv;
#else
	#if defined( USE_MAP ) || defined( USE_ALPHAMAP )
		uniform mat3 uvTransform;
	#endif
#endif
#ifdef USE_MAP
	uniform sampler2D map;
#endif
#ifdef USE_ALPHAMAP
	uniform sampler2D alphaMap;
#endif`,p4=`float metalnessFactor = metalness;
#ifdef USE_METALNESSMAP
	vec4 texelMetalness = texture2D( metalnessMap, vMetalnessMapUv );
	metalnessFactor *= texelMetalness.b;
#endif`,m4=`#ifdef USE_METALNESSMAP
	uniform sampler2D metalnessMap;
#endif`,f4=`#ifdef USE_INSTANCING_MORPH
	float morphTargetInfluences[ MORPHTARGETS_COUNT ];
	float morphTargetBaseInfluence = texelFetch( morphTexture, ivec2( 0, gl_InstanceID ), 0 ).r;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		morphTargetInfluences[i] =  texelFetch( morphTexture, ivec2( i + 1, gl_InstanceID ), 0 ).r;
	}
#endif`,T4=`#if defined( USE_MORPHCOLORS )
	#if defined( USE_COLOR_ALPHA )
		vColor *= morphTargetBaseInfluence;
	#elif defined( USE_COLOR )
		vColor.rgb *= morphTargetBaseInfluence;
	#endif
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		#if defined( USE_COLOR_ALPHA )
			if ( morphTargetInfluences[ i ] != 0.0 ) vColor += getMorph( gl_VertexID, i, 2 ) * morphTargetInfluences[ i ];
		#elif defined( USE_COLOR )
			if ( morphTargetInfluences[ i ] != 0.0 ) vColor.rgb += getMorph( gl_VertexID, i, 2 ).rgb * morphTargetInfluences[ i ];
		#endif
	}
#endif`,Q4=`#ifdef USE_MORPHNORMALS
	objectNormal *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		if ( morphTargetInfluences[ i ] != 0.0 ) objectNormal += getMorph( gl_VertexID, i, 1 ).xyz * morphTargetInfluences[ i ];
	}
#endif`,g4=`#ifdef USE_MORPHTARGETS
	#ifndef USE_INSTANCING_MORPH
		uniform float morphTargetBaseInfluence;
		uniform float morphTargetInfluences[ MORPHTARGETS_COUNT ];
	#endif
	uniform sampler2DArray morphTargetsTexture;
	uniform ivec2 morphTargetsTextureSize;
	vec4 getMorph( const in int vertexIndex, const in int morphTargetIndex, const in int offset ) {
		int texelIndex = vertexIndex * MORPHTARGETS_TEXTURE_STRIDE + offset;
		int y = texelIndex / morphTargetsTextureSize.x;
		int x = texelIndex - y * morphTargetsTextureSize.x;
		ivec3 morphUV = ivec3( x, y, morphTargetIndex );
		return texelFetch( morphTargetsTexture, morphUV, 0 );
	}
#endif`,x4=`#ifdef USE_MORPHTARGETS
	transformed *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		if ( morphTargetInfluences[ i ] != 0.0 ) transformed += getMorph( gl_VertexID, i, 0 ).xyz * morphTargetInfluences[ i ];
	}
#endif`,_4=`float faceDirection = gl_FrontFacing ? 1.0 : - 1.0;
#ifdef FLAT_SHADED
	vec3 fdx = dFdx( vViewPosition );
	vec3 fdy = dFdy( vViewPosition );
	vec3 normal = normalize( cross( fdx, fdy ) );
#else
	vec3 normal = normalize( vNormal );
	#ifdef DOUBLE_SIDED
		normal *= faceDirection;
	#endif
#endif
#if defined( USE_NORMALMAP_TANGENTSPACE ) || defined( USE_CLEARCOAT_NORMALMAP ) || defined( USE_ANISOTROPY )
	#ifdef USE_TANGENT
		mat3 tbn = mat3( normalize( vTangent ), normalize( vBitangent ), normal );
	#else
		mat3 tbn = getTangentFrame( - vViewPosition, normal,
		#if defined( USE_NORMALMAP )
			vNormalMapUv
		#elif defined( USE_CLEARCOAT_NORMALMAP )
			vClearcoatNormalMapUv
		#else
			vUv
		#endif
		);
	#endif
	#ifdef DOUBLE_SIDED
		tbn[0] *= faceDirection;
		tbn[1] *= faceDirection;
	#endif
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	#ifdef USE_TANGENT
		mat3 tbn2 = mat3( normalize( vTangent ), normalize( vBitangent ), normal );
	#else
		mat3 tbn2 = getTangentFrame( - vViewPosition, normal, vClearcoatNormalMapUv );
	#endif
	#ifdef DOUBLE_SIDED
		tbn2[0] *= faceDirection;
		tbn2[1] *= faceDirection;
	#endif
#endif
vec3 nonPerturbedNormal = normal;`,v4=`#ifdef USE_NORMALMAP_OBJECTSPACE
	normal = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
	#ifdef FLIP_SIDED
		normal = - normal;
	#endif
	#ifdef DOUBLE_SIDED
		normal = normal * faceDirection;
	#endif
	normal = normalize( normalMatrix * normal );
#elif defined( USE_NORMALMAP_TANGENTSPACE )
	vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
	#if defined( USE_PACKED_NORMALMAP )
		mapN = vec3( mapN.xy, sqrt( saturate( 1.0 - dot( mapN.xy, mapN.xy ) ) ) );
	#endif
	mapN.xy *= normalScale;
	normal = normalize( tbn * mapN );
#elif defined( USE_BUMPMAP )
	normal = perturbNormalArb( - vViewPosition, normal, dHdxy_fwd(), faceDirection );
#endif`,w4=`#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif`,y4=`#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif`,M4=`#ifndef FLAT_SHADED
	vNormal = normalize( transformedNormal );
	#ifdef USE_TANGENT
		vTangent = normalize( transformedTangent );
		vBitangent = normalize( cross( vNormal, vTangent ) * tangent.w );
		#ifdef FLIP_SIDED
			vBitangent = - vBitangent;
		#endif
	#endif
#endif`,E4=`#ifdef USE_NORMALMAP
	uniform sampler2D normalMap;
	uniform vec2 normalScale;
#endif
#ifdef USE_NORMALMAP_OBJECTSPACE
	uniform mat3 normalMatrix;
#endif
#if ! defined ( USE_TANGENT ) && ( defined ( USE_NORMALMAP_TANGENTSPACE ) || defined ( USE_CLEARCOAT_NORMALMAP ) || defined( USE_ANISOTROPY ) )
	mat3 getTangentFrame( vec3 eye_pos, vec3 surf_norm, vec2 uv ) {
		vec3 q0 = dFdx( eye_pos.xyz );
		vec3 q1 = dFdy( eye_pos.xyz );
		vec2 st0 = dFdx( uv.st );
		vec2 st1 = dFdy( uv.st );
		vec3 N = surf_norm;
		vec3 q1perp = cross( q1, N );
		vec3 q0perp = cross( N, q0 );
		vec3 T = q1perp * st0.x + q0perp * st1.x;
		vec3 B = q1perp * st0.y + q0perp * st1.y;
		float det = max( dot( T, T ), dot( B, B ) );
		float scale = ( det == 0.0 ) ? 0.0 : inversesqrt( det );
		return mat3( T * scale, B * scale, N );
	}
#endif`,b4=`#ifdef USE_CLEARCOAT
	vec3 clearcoatNormal = nonPerturbedNormal;
#endif`,k4=`#ifdef USE_CLEARCOAT_NORMALMAP
	vec3 clearcoatMapN = texture2D( clearcoatNormalMap, vClearcoatNormalMapUv ).xyz * 2.0 - 1.0;
	clearcoatMapN.xy *= clearcoatNormalScale;
	clearcoatNormal = normalize( tbn2 * clearcoatMapN );
#endif`,S4=`#ifdef USE_CLEARCOATMAP
	uniform sampler2D clearcoatMap;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	uniform sampler2D clearcoatNormalMap;
	uniform vec2 clearcoatNormalScale;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	uniform sampler2D clearcoatRoughnessMap;
#endif`,A4=`#ifdef USE_IRIDESCENCEMAP
	uniform sampler2D iridescenceMap;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	uniform sampler2D iridescenceThicknessMap;
#endif`,C4=`#ifdef OPAQUE
diffuseColor.a = 1.0;
#endif
#ifdef USE_TRANSMISSION
diffuseColor.a *= material.transmissionAlpha;
#endif
gl_FragColor = vec4( outgoingLight, diffuseColor.a );`,L4=`vec3 packNormalToRGB( const in vec3 normal ) {
	return normalize( normal ) * 0.5 + 0.5;
}
vec3 unpackRGBToNormal( const in vec3 rgb ) {
	return 2.0 * rgb.xyz - 1.0;
}
const float PackUpscale = 256. / 255.;const float UnpackDownscale = 255. / 256.;const float ShiftRight8 = 1. / 256.;
const float Inv255 = 1. / 255.;
const vec4 PackFactors = vec4( 1.0, 256.0, 256.0 * 256.0, 256.0 * 256.0 * 256.0 );
const vec2 UnpackFactors2 = vec2( UnpackDownscale, 1.0 / PackFactors.g );
const vec3 UnpackFactors3 = vec3( UnpackDownscale / PackFactors.rg, 1.0 / PackFactors.b );
const vec4 UnpackFactors4 = vec4( UnpackDownscale / PackFactors.rgb, 1.0 / PackFactors.a );
vec4 packDepthToRGBA( const in float v ) {
	if( v <= 0.0 )
		return vec4( 0., 0., 0., 0. );
	if( v >= 1.0 )
		return vec4( 1., 1., 1., 1. );
	float vuf;
	float af = modf( v * PackFactors.a, vuf );
	float bf = modf( vuf * ShiftRight8, vuf );
	float gf = modf( vuf * ShiftRight8, vuf );
	return vec4( vuf * Inv255, gf * PackUpscale, bf * PackUpscale, af );
}
vec3 packDepthToRGB( const in float v ) {
	if( v <= 0.0 )
		return vec3( 0., 0., 0. );
	if( v >= 1.0 )
		return vec3( 1., 1., 1. );
	float vuf;
	float bf = modf( v * PackFactors.b, vuf );
	float gf = modf( vuf * ShiftRight8, vuf );
	return vec3( vuf * Inv255, gf * PackUpscale, bf );
}
vec2 packDepthToRG( const in float v ) {
	if( v <= 0.0 )
		return vec2( 0., 0. );
	if( v >= 1.0 )
		return vec2( 1., 1. );
	float vuf;
	float gf = modf( v * 256., vuf );
	return vec2( vuf * Inv255, gf );
}
float unpackRGBAToDepth( const in vec4 v ) {
	return dot( v, UnpackFactors4 );
}
float unpackRGBToDepth( const in vec3 v ) {
	return dot( v, UnpackFactors3 );
}
float unpackRGToDepth( const in vec2 v ) {
	return v.r * UnpackFactors2.r + v.g * UnpackFactors2.g;
}
vec4 pack2HalfToRGBA( const in vec2 v ) {
	vec4 r = vec4( v.x, fract( v.x * 255.0 ), v.y, fract( v.y * 255.0 ) );
	return vec4( r.x - r.y / 255.0, r.y, r.z - r.w / 255.0, r.w );
}
vec2 unpackRGBATo2Half( const in vec4 v ) {
	return vec2( v.x + ( v.y / 255.0 ), v.z + ( v.w / 255.0 ) );
}
float viewZToOrthographicDepth( const in float viewZ, const in float near, const in float far ) {
	return ( viewZ + near ) / ( near - far );
}
float orthographicDepthToViewZ( const in float depth, const in float near, const in float far ) {
	#ifdef USE_REVERSED_DEPTH_BUFFER
	
		return depth * ( far - near ) - far;
	#else
		return depth * ( near - far ) - near;
	#endif
}
float viewZToPerspectiveDepth( const in float viewZ, const in float near, const in float far ) {
	return ( ( near + viewZ ) * far ) / ( ( far - near ) * viewZ );
}
float perspectiveDepthToViewZ( const in float depth, const in float near, const in float far ) {
	
	#ifdef USE_REVERSED_DEPTH_BUFFER
		return ( near * far ) / ( ( near - far ) * depth - near );
	#else
		return ( near * far ) / ( ( far - near ) * depth - far );
	#endif
}`,R4=`#ifdef PREMULTIPLIED_ALPHA
	gl_FragColor.rgb *= gl_FragColor.a;
#endif`,D4=`vec4 mvPosition = vec4( transformed, 1.0 );
#ifdef USE_BATCHING
	mvPosition = batchingMatrix * mvPosition;
#endif
#ifdef USE_INSTANCING
	mvPosition = instanceMatrix * mvPosition;
#endif
mvPosition = modelViewMatrix * mvPosition;
gl_Position = projectionMatrix * mvPosition;`,H4=`#ifdef DITHERING
	gl_FragColor.rgb = dithering( gl_FragColor.rgb );
#endif`,F4=`#ifdef DITHERING
	vec3 dithering( vec3 color ) {
		float grid_position = rand( gl_FragCoord.xy );
		vec3 dither_shift_RGB = vec3( 0.25 / 255.0, -0.25 / 255.0, 0.25 / 255.0 );
		dither_shift_RGB = mix( 2.0 * dither_shift_RGB, -2.0 * dither_shift_RGB, grid_position );
		return color + dither_shift_RGB;
	}
#endif`,P4=`float roughnessFactor = roughness;
#ifdef USE_ROUGHNESSMAP
	vec4 texelRoughness = texture2D( roughnessMap, vRoughnessMapUv );
	roughnessFactor *= texelRoughness.g;
#endif`,I4=`#ifdef USE_ROUGHNESSMAP
	uniform sampler2D roughnessMap;
#endif`,N4=`#if NUM_SPOT_LIGHT_COORDS > 0
	varying vec4 vSpotLightCoord[ NUM_SPOT_LIGHT_COORDS ];
#endif
#if NUM_SPOT_LIGHT_MAPS > 0
	uniform sampler2D spotLightMap[ NUM_SPOT_LIGHT_MAPS ];
#endif
#ifdef USE_SHADOWMAP
	#if NUM_SUN_LIGHT_SHADOWS > 0
		#define SUN_LIGHT_CASCADES 2
		#if defined( SHADOWMAP_TYPE_PCF )
			uniform sampler2DShadow sunShadowMap[ NUM_SUN_LIGHT_SHADOWS ];
		#else
			uniform sampler2D sunShadowMap[ NUM_SUN_LIGHT_SHADOWS ];
		#endif
		uniform mat4 sunShadowMatrix[ NUM_SUN_LIGHT_SHADOWS * SUN_LIGHT_CASCADES ];
		uniform vec4 sunShadowCascade[ NUM_SUN_LIGHT_SHADOWS * SUN_LIGHT_CASCADES ];
		varying vec4 vSunShadowWorldPosition;
		varying vec3 vSunShadowWorldNormal;
		struct SunLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform SunLightShadow sunLightShadows[ NUM_SUN_LIGHT_SHADOWS ];
	#endif
	#if NUM_DIR_LIGHT_SHADOWS > 0
		#if defined( SHADOWMAP_TYPE_PCF )
			uniform sampler2DShadow directionalShadowMap[ NUM_DIR_LIGHT_SHADOWS ];
		#else
			uniform sampler2D directionalShadowMap[ NUM_DIR_LIGHT_SHADOWS ];
		#endif
		varying vec4 vDirectionalShadowCoord[ NUM_DIR_LIGHT_SHADOWS ];
		struct DirectionalLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform DirectionalLightShadow directionalLightShadows[ NUM_DIR_LIGHT_SHADOWS ];
	#endif
	#if NUM_SPOT_LIGHT_SHADOWS > 0
		#if defined( SHADOWMAP_TYPE_PCF )
			uniform sampler2DShadow spotShadowMap[ NUM_SPOT_LIGHT_SHADOWS ];
		#else
			uniform sampler2D spotShadowMap[ NUM_SPOT_LIGHT_SHADOWS ];
		#endif
		struct SpotLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform SpotLightShadow spotLightShadows[ NUM_SPOT_LIGHT_SHADOWS ];
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
		#if defined( SHADOWMAP_TYPE_PCF )
			uniform samplerCubeShadow pointShadowMap[ NUM_POINT_LIGHT_SHADOWS ];
		#elif defined( SHADOWMAP_TYPE_BASIC )
			uniform samplerCube pointShadowMap[ NUM_POINT_LIGHT_SHADOWS ];
		#endif
		varying vec4 vPointShadowCoord[ NUM_POINT_LIGHT_SHADOWS ];
		struct PointLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
			float shadowCameraNear;
			float shadowCameraFar;
		};
		uniform PointLightShadow pointLightShadows[ NUM_POINT_LIGHT_SHADOWS ];
	#endif
	#if defined( SHADOWMAP_TYPE_PCF )
		float interleavedGradientNoise( vec2 position ) {
			return fract( 52.9829189 * fract( dot( position, vec2( 0.06711056, 0.00583715 ) ) ) );
		}
		vec2 vogelDiskSample( int sampleIndex, int samplesCount, float phi ) {
			const float goldenAngle = 2.399963229728653;
			float r = sqrt( ( float( sampleIndex ) + 0.5 ) / float( samplesCount ) );
			float theta = float( sampleIndex ) * goldenAngle + phi;
			return vec2( cos( theta ), sin( theta ) ) * r;
		}
	#endif
	#if defined( SHADOWMAP_TYPE_PCF )
		float getShadow( sampler2DShadow shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord ) {
			float shadow = 1.0;
			shadowCoord.xyz /= shadowCoord.w;
			#ifdef USE_REVERSED_DEPTH_BUFFER
				shadowCoord.z -= shadowBias;
			#else
				shadowCoord.z += shadowBias;
			#endif
			bool inFrustum = shadowCoord.x >= 0.0 && shadowCoord.x <= 1.0 && shadowCoord.y >= 0.0 && shadowCoord.y <= 1.0;
			bool frustumTest = inFrustum && shadowCoord.z <= 1.0;
			if ( frustumTest ) {
				vec2 texelSize = vec2( 1.0 ) / shadowMapSize;
				vec2 radius = shadowRadius * texelSize;
				float phi = interleavedGradientNoise( gl_FragCoord.xy ) * PI2;
				shadow = (
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 0, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 1, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 2, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 3, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 4, 5, phi ) * radius, shadowCoord.z ) )
				) * 0.2;
			}
			return mix( 1.0, shadow, shadowIntensity );
		}
	#elif defined( SHADOWMAP_TYPE_VSM )
		float getShadow( sampler2D shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord ) {
			float shadow = 1.0;
			shadowCoord.xyz /= shadowCoord.w;
			#ifdef USE_REVERSED_DEPTH_BUFFER
				shadowCoord.z -= shadowBias;
			#else
				shadowCoord.z += shadowBias;
			#endif
			bool inFrustum = shadowCoord.x >= 0.0 && shadowCoord.x <= 1.0 && shadowCoord.y >= 0.0 && shadowCoord.y <= 1.0;
			bool frustumTest = inFrustum && shadowCoord.z <= 1.0;
			if ( frustumTest ) {
				vec2 distribution = texture2D( shadowMap, shadowCoord.xy ).rg;
				float mean = distribution.x;
				float variance = distribution.y * distribution.y;
				#ifdef USE_REVERSED_DEPTH_BUFFER
					float hard_shadow = step( mean, shadowCoord.z );
				#else
					float hard_shadow = step( shadowCoord.z, mean );
				#endif
				
				if ( hard_shadow == 1.0 ) {
					shadow = 1.0;
				} else {
					variance = max( variance, 0.0000001 );
					float d = shadowCoord.z - mean;
					float p_max = variance / ( variance + d * d );
					p_max = clamp( ( p_max - 0.3 ) / 0.65, 0.0, 1.0 );
					shadow = max( hard_shadow, p_max );
				}
			}
			return mix( 1.0, shadow, shadowIntensity );
		}
	#else
		float getShadow( sampler2D shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord ) {
			float shadow = 1.0;
			shadowCoord.xyz /= shadowCoord.w;
			#ifdef USE_REVERSED_DEPTH_BUFFER
				shadowCoord.z -= shadowBias;
			#else
				shadowCoord.z += shadowBias;
			#endif
			bool inFrustum = shadowCoord.x >= 0.0 && shadowCoord.x <= 1.0 && shadowCoord.y >= 0.0 && shadowCoord.y <= 1.0;
			bool frustumTest = inFrustum && shadowCoord.z <= 1.0;
			if ( frustumTest ) {
				float depth = texture2D( shadowMap, shadowCoord.xy ).r;
				#ifdef USE_REVERSED_DEPTH_BUFFER
					shadow = step( depth, shadowCoord.z );
				#else
					shadow = step( shadowCoord.z, depth );
				#endif
			}
			return mix( 1.0, shadow, shadowIntensity );
		}
	#endif
	#if NUM_SUN_LIGHT_SHADOWS > 0
		float getSunShadow(
			#if defined( SHADOWMAP_TYPE_PCF )
				sampler2DShadow shadowMap,
			#else
				sampler2D shadowMap,
			#endif
			SunLightShadow sunLightShadow,
			int shadowIndex
		) {
			vec4 shadowWorldPosition = vec4( vSunShadowWorldPosition.xyz + vSunShadowWorldNormal * sunLightShadow.shadowNormalBias, 1.0 );
			float viewDepth = vSunShadowWorldPosition.w;
			int cascadeOffset = shadowIndex * SUN_LIGHT_CASCADES;
			float shadow = 1.0;
			for ( int i = SUN_LIGHT_CASCADES - 1; i >= 0; i -- ) {
				vec4 cascade = sunShadowCascade[ cascadeOffset + i ];
				if ( viewDepth >= cascade.x && viewDepth < cascade.y ) {
					float cascadeShadow = getShadow(
						shadowMap,
						sunLightShadow.shadowMapSize,
						sunLightShadow.shadowIntensity,
						sunLightShadow.shadowBias,
						sunLightShadow.shadowRadius,
						sunShadowMatrix[ cascadeOffset + i ] * shadowWorldPosition
					);
					shadow = mix( cascadeShadow, shadow, smoothstep( cascade.z, cascade.y, viewDepth ) );
				}
			}
			return shadow;
		}
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
	#if defined( SHADOWMAP_TYPE_PCF )
	float getPointShadow( samplerCubeShadow shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord, float shadowCameraNear, float shadowCameraFar ) {
		float shadow = 1.0;
		vec3 lightToPosition = shadowCoord.xyz;
		vec3 bd3D = normalize( lightToPosition );
		vec3 absVec = abs( lightToPosition );
		float viewSpaceZ = max( max( absVec.x, absVec.y ), absVec.z );
		if ( viewSpaceZ - shadowCameraFar <= 0.0 && viewSpaceZ - shadowCameraNear >= 0.0 ) {
			float lightDistance = length( lightToPosition );
			float depthRange = shadowCameraFar - shadowCameraNear;
			#ifdef USE_REVERSED_DEPTH_BUFFER
				float depthA = - shadowCameraNear / depthRange - shadowBias;
				float depthB = shadowCameraNear * shadowCameraFar / ( depthRange * lightDistance );
			#else
				float depthA = shadowCameraFar / depthRange + shadowBias;
				float depthB = - shadowCameraNear * shadowCameraFar / ( depthRange * lightDistance );
			#endif
			float texelSize = shadowRadius / shadowMapSize.x;
			vec3 absDir = abs( bd3D );
			vec3 tangent = absDir.x > absDir.z ? vec3( 0.0, 1.0, 0.0 ) : vec3( 1.0, 0.0, 0.0 );
			tangent = normalize( cross( bd3D, tangent ) );
			vec3 bitangent = cross( bd3D, tangent );
			float phi = interleavedGradientNoise( gl_FragCoord.xy ) * PI2;
			shadow = 0.0;
			for ( int i = 0; i < 5; i ++ ) {
				vec2 offset = vogelDiskSample( i, 5, phi );
				vec3 direction = bd3D + ( tangent * offset.x + bitangent * offset.y ) * texelSize;
				vec3 absDirection = abs( direction );
				float dp = depthA + depthB / max( max( absDirection.x, absDirection.y ), absDirection.z );
				shadow += texture( shadowMap, vec4( direction, dp ) );
			}
			shadow *= 0.2;
		}
		return mix( 1.0, shadow, shadowIntensity );
	}
	#elif defined( SHADOWMAP_TYPE_BASIC )
	float getPointShadow( samplerCube shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord, float shadowCameraNear, float shadowCameraFar ) {
		float shadow = 1.0;
		vec3 lightToPosition = shadowCoord.xyz;
		vec3 absVec = abs( lightToPosition );
		float viewSpaceZ = max( max( absVec.x, absVec.y ), absVec.z );
		if ( viewSpaceZ - shadowCameraFar <= 0.0 && viewSpaceZ - shadowCameraNear >= 0.0 ) {
			float dp = ( shadowCameraFar * ( viewSpaceZ - shadowCameraNear ) ) / ( viewSpaceZ * ( shadowCameraFar - shadowCameraNear ) );
			dp += shadowBias;
			vec3 bd3D = normalize( lightToPosition );
			float depth = textureCube( shadowMap, bd3D ).r;
			#ifdef USE_REVERSED_DEPTH_BUFFER
				depth = 1.0 - depth;
			#endif
			shadow = step( dp, depth );
		}
		return mix( 1.0, shadow, shadowIntensity );
	}
	#endif
	#endif
#endif`,V4=`#if NUM_SPOT_LIGHT_COORDS > 0
	uniform mat4 spotLightMatrix[ NUM_SPOT_LIGHT_COORDS ];
	varying vec4 vSpotLightCoord[ NUM_SPOT_LIGHT_COORDS ];
#endif
#ifdef USE_SHADOWMAP
	#if NUM_SUN_LIGHT_SHADOWS > 0
		varying vec4 vSunShadowWorldPosition;
		varying vec3 vSunShadowWorldNormal;
	#endif
	#if NUM_DIR_LIGHT_SHADOWS > 0
		uniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ];
		varying vec4 vDirectionalShadowCoord[ NUM_DIR_LIGHT_SHADOWS ];
		struct DirectionalLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform DirectionalLightShadow directionalLightShadows[ NUM_DIR_LIGHT_SHADOWS ];
	#endif
	#if NUM_SPOT_LIGHT_SHADOWS > 0
		struct SpotLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform SpotLightShadow spotLightShadows[ NUM_SPOT_LIGHT_SHADOWS ];
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
		uniform mat4 pointShadowMatrix[ NUM_POINT_LIGHT_SHADOWS ];
		varying vec4 vPointShadowCoord[ NUM_POINT_LIGHT_SHADOWS ];
		struct PointLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
			float shadowCameraNear;
			float shadowCameraFar;
		};
		uniform PointLightShadow pointLightShadows[ NUM_POINT_LIGHT_SHADOWS ];
	#endif
#endif`,U4=`#if ( defined( USE_SHADOWMAP ) && ( NUM_DIR_LIGHT_SHADOWS > 0 || NUM_SUN_LIGHT_SHADOWS > 0 || NUM_POINT_LIGHT_SHADOWS > 0 ) ) || ( NUM_SPOT_LIGHT_COORDS > 0 )
	#ifdef HAS_NORMAL
		vec3 shadowWorldNormal = transformNormalByInverseViewMatrix( transformedNormal, viewMatrix );
	#else
		vec3 shadowWorldNormal = vec3( 0.0 );
	#endif
	vec4 shadowWorldPosition;
#endif
#if defined( USE_SHADOWMAP )
	#if NUM_SUN_LIGHT_SHADOWS > 0
		vSunShadowWorldPosition = vec4( worldPosition.xyz, - mvPosition.z );
		vSunShadowWorldNormal = shadowWorldNormal;
	#endif
	#if NUM_DIR_LIGHT_SHADOWS > 0
		#pragma unroll_loop_start
		for ( int i = 0; i < NUM_DIR_LIGHT_SHADOWS; i ++ ) {
			shadowWorldPosition = worldPosition + vec4( shadowWorldNormal * directionalLightShadows[ i ].shadowNormalBias, 0 );
			vDirectionalShadowCoord[ i ] = directionalShadowMatrix[ i ] * shadowWorldPosition;
		}
		#pragma unroll_loop_end
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
		#pragma unroll_loop_start
		for ( int i = 0; i < NUM_POINT_LIGHT_SHADOWS; i ++ ) {
			shadowWorldPosition = worldPosition + vec4( shadowWorldNormal * pointLightShadows[ i ].shadowNormalBias, 0 );
			vPointShadowCoord[ i ] = pointShadowMatrix[ i ] * shadowWorldPosition;
		}
		#pragma unroll_loop_end
	#endif
#endif
#if NUM_SPOT_LIGHT_COORDS > 0
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_SPOT_LIGHT_COORDS; i ++ ) {
		shadowWorldPosition = worldPosition;
		#if ( defined( USE_SHADOWMAP ) && UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS )
			shadowWorldPosition.xyz += shadowWorldNormal * spotLightShadows[ i ].shadowNormalBias;
		#endif
		vSpotLightCoord[ i ] = spotLightMatrix[ i ] * shadowWorldPosition;
	}
	#pragma unroll_loop_end
#endif`,B4=`float getShadowMask() {
	float shadow = 1.0;
	#ifdef USE_SHADOWMAP
	#if NUM_SUN_LIGHT_SHADOWS > 0
	SunLightShadow sunLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_SUN_LIGHT_SHADOWS; i ++ ) {
		sunLight = sunLightShadows[ i ];
		shadow *= receiveShadow ? getSunShadow( sunShadowMap[ i ], sunLight, UNROLLED_LOOP_INDEX ) : 1.0;
	}
	#pragma unroll_loop_end
	#endif
	#if NUM_DIR_LIGHT_SHADOWS > 0
	DirectionalLightShadow directionalLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_DIR_LIGHT_SHADOWS; i ++ ) {
		directionalLight = directionalLightShadows[ i ];
		shadow *= receiveShadow ? getShadow( directionalShadowMap[ i ], directionalLight.shadowMapSize, directionalLight.shadowIntensity, directionalLight.shadowBias, directionalLight.shadowRadius, vDirectionalShadowCoord[ i ] ) : 1.0;
	}
	#pragma unroll_loop_end
	#endif
	#if NUM_SPOT_LIGHT_SHADOWS > 0
	SpotLightShadow spotLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_SPOT_LIGHT_SHADOWS; i ++ ) {
		spotLight = spotLightShadows[ i ];
		shadow *= receiveShadow ? getShadow( spotShadowMap[ i ], spotLight.shadowMapSize, spotLight.shadowIntensity, spotLight.shadowBias, spotLight.shadowRadius, vSpotLightCoord[ i ] ) : 1.0;
	}
	#pragma unroll_loop_end
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0 && ( defined( SHADOWMAP_TYPE_PCF ) || defined( SHADOWMAP_TYPE_BASIC ) )
	PointLightShadow pointLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_POINT_LIGHT_SHADOWS; i ++ ) {
		pointLight = pointLightShadows[ i ];
		shadow *= receiveShadow ? getPointShadow( pointShadowMap[ i ], pointLight.shadowMapSize, pointLight.shadowIntensity, pointLight.shadowBias, pointLight.shadowRadius, vPointShadowCoord[ i ], pointLight.shadowCameraNear, pointLight.shadowCameraFar ) : 1.0;
	}
	#pragma unroll_loop_end
	#endif
	#endif
	return shadow;
}`,O4=`#ifdef USE_SKINNING
	mat4 boneMatX = getBoneMatrix( skinIndex.x );
	mat4 boneMatY = getBoneMatrix( skinIndex.y );
	mat4 boneMatZ = getBoneMatrix( skinIndex.z );
	mat4 boneMatW = getBoneMatrix( skinIndex.w );
#endif`,z4=`#ifdef USE_SKINNING
	uniform mat4 bindMatrix;
	uniform mat4 bindMatrixInverse;
	uniform highp sampler2D boneTexture;
	mat4 getBoneMatrix( const in float i ) {
		int size = textureSize( boneTexture, 0 ).x;
		int j = int( i ) * 4;
		int x = j % size;
		int y = j / size;
		vec4 v1 = texelFetch( boneTexture, ivec2( x, y ), 0 );
		vec4 v2 = texelFetch( boneTexture, ivec2( x + 1, y ), 0 );
		vec4 v3 = texelFetch( boneTexture, ivec2( x + 2, y ), 0 );
		vec4 v4 = texelFetch( boneTexture, ivec2( x + 3, y ), 0 );
		return mat4( v1, v2, v3, v4 );
	}
#endif`,G4=`#ifdef USE_SKINNING
	vec4 skinVertex = bindMatrix * vec4( transformed, 1.0 );
	vec4 skinned = vec4( 0.0 );
	skinned += boneMatX * skinVertex * skinWeight.x;
	skinned += boneMatY * skinVertex * skinWeight.y;
	skinned += boneMatZ * skinVertex * skinWeight.z;
	skinned += boneMatW * skinVertex * skinWeight.w;
	transformed = ( bindMatrixInverse * skinned ).xyz;
#endif`,Z4=`#ifdef USE_SKINNING
	mat4 skinMatrix = mat4( 0.0 );
	skinMatrix += skinWeight.x * boneMatX;
	skinMatrix += skinWeight.y * boneMatY;
	skinMatrix += skinWeight.z * boneMatZ;
	skinMatrix += skinWeight.w * boneMatW;
	skinMatrix = bindMatrixInverse * skinMatrix * bindMatrix;
	objectNormal = vec4( skinMatrix * vec4( objectNormal, 0.0 ) ).xyz;
	#ifdef USE_TANGENT
		objectTangent = vec4( skinMatrix * vec4( objectTangent, 0.0 ) ).xyz;
	#endif
#endif`,W4=`float specularStrength;
#ifdef USE_SPECULARMAP
	vec4 texelSpecular = texture2D( specularMap, vSpecularMapUv );
	specularStrength = texelSpecular.r;
#else
	specularStrength = 1.0;
#endif`,X4=`#ifdef USE_SPECULARMAP
	uniform sampler2D specularMap;
#endif`,q4=`#if defined( TONE_MAPPING )
	gl_FragColor.rgb = toneMapping( gl_FragColor.rgb );
#endif`,j4=`#ifndef saturate
#define saturate( a ) clamp( a, 0.0, 1.0 )
#endif
uniform float toneMappingExposure;
vec3 LinearToneMapping( vec3 color ) {
	return saturate( toneMappingExposure * color );
}
vec3 ReinhardToneMapping( vec3 color ) {
	color *= toneMappingExposure;
	return saturate( color / ( vec3( 1.0 ) + color ) );
}
vec3 CineonToneMapping( vec3 color ) {
	color *= toneMappingExposure;
	color = max( vec3( 0.0 ), color - 0.004 );
	return pow( ( color * ( 6.2 * color + 0.5 ) ) / ( color * ( 6.2 * color + 1.7 ) + 0.06 ), vec3( 2.2 ) );
}
vec3 RRTAndODTFit( vec3 v ) {
	vec3 a = v * ( v + 0.0245786 ) - 0.000090537;
	vec3 b = v * ( 0.983729 * v + 0.4329510 ) + 0.238081;
	return a / b;
}
vec3 ACESFilmicToneMapping( vec3 color ) {
	const mat3 ACESInputMat = mat3(
		vec3( 0.59719, 0.07600, 0.02840 ),		vec3( 0.35458, 0.90834, 0.13383 ),
		vec3( 0.04823, 0.01566, 0.83777 )
	);
	const mat3 ACESOutputMat = mat3(
		vec3(  1.60475, -0.10208, -0.00327 ),		vec3( -0.53108,  1.10813, -0.07276 ),
		vec3( -0.07367, -0.00605,  1.07602 )
	);
	color *= toneMappingExposure / 0.6;
	color = ACESInputMat * color;
	color = RRTAndODTFit( color );
	color = ACESOutputMat * color;
	return saturate( color );
}
const mat3 LINEAR_REC2020_TO_LINEAR_SRGB = mat3(
	vec3( 1.6605, - 0.1246, - 0.0182 ),
	vec3( - 0.5876, 1.1329, - 0.1006 ),
	vec3( - 0.0728, - 0.0083, 1.1187 )
);
const mat3 LINEAR_SRGB_TO_LINEAR_REC2020 = mat3(
	vec3( 0.6274, 0.0691, 0.0164 ),
	vec3( 0.3293, 0.9195, 0.0880 ),
	vec3( 0.0433, 0.0113, 0.8956 )
);
vec3 agxDefaultContrastApprox( vec3 x ) {
	vec3 x2 = x * x;
	vec3 x4 = x2 * x2;
	return + 15.5 * x4 * x2
		- 40.14 * x4 * x
		+ 31.96 * x4
		- 6.868 * x2 * x
		+ 0.4298 * x2
		+ 0.1191 * x
		- 0.00232;
}
vec3 AgXToneMapping( vec3 color ) {
	const mat3 AgXInsetMatrix = mat3(
		vec3( 0.856627153315983, 0.137318972929847, 0.11189821299995 ),
		vec3( 0.0951212405381588, 0.761241990602591, 0.0767994186031903 ),
		vec3( 0.0482516061458583, 0.101439036467562, 0.811302368396859 )
	);
	const mat3 AgXOutsetMatrix = mat3(
		vec3( 1.1271005818144368, - 0.1413297634984383, - 0.14132976349843826 ),
		vec3( - 0.11060664309660323, 1.157823702216272, - 0.11060664309660294 ),
		vec3( - 0.016493938717834573, - 0.016493938717834257, 1.2519364065950405 )
	);
	const float AgxMinEv = - 12.47393;	const float AgxMaxEv = 4.026069;
	color *= toneMappingExposure;
	color = LINEAR_SRGB_TO_LINEAR_REC2020 * color;
	color = AgXInsetMatrix * color;
	color = max( color, 1e-10 );	color = log2( color );
	color = ( color - AgxMinEv ) / ( AgxMaxEv - AgxMinEv );
	color = clamp( color, 0.0, 1.0 );
	color = agxDefaultContrastApprox( color );
	color = AgXOutsetMatrix * color;
	color = pow( max( vec3( 0.0 ), color ), vec3( 2.2 ) );
	color = LINEAR_REC2020_TO_LINEAR_SRGB * color;
	color = clamp( color, 0.0, 1.0 );
	return color;
}
vec3 NeutralToneMapping( vec3 color ) {
	const float StartCompression = 0.8 - 0.04;
	const float Desaturation = 0.15;
	color *= toneMappingExposure;
	float x = min( color.r, min( color.g, color.b ) );
	float offset = x < 0.08 ? x - 6.25 * x * x : 0.04;
	color -= offset;
	float peak = max( color.r, max( color.g, color.b ) );
	if ( peak < StartCompression ) return color;
	float d = 1. - StartCompression;
	float newPeak = 1. - d * d / ( peak + d - StartCompression );
	color *= newPeak / peak;
	float g = 1. - 1. / ( Desaturation * ( peak - newPeak ) + 1. );
	return mix( color, vec3( newPeak ), g );
}
vec3 CustomToneMapping( vec3 color ) { return color; }`,Y4=`#ifdef USE_TRANSMISSION
	material.transmission = transmission;
	material.transmissionAlpha = 1.0;
	material.thickness = thickness;
	material.attenuationDistance = attenuationDistance;
	material.attenuationColor = attenuationColor;
	#ifdef USE_TRANSMISSIONMAP
		material.transmission *= texture2D( transmissionMap, vTransmissionMapUv ).r;
	#endif
	#ifdef USE_THICKNESSMAP
		material.thickness *= texture2D( thicknessMap, vThicknessMapUv ).g;
	#endif
	vec3 pos = vWorldPosition;
	vec3 v = normalize( cameraPosition - pos );
	vec3 n = transformNormalByInverseViewMatrix( normal, viewMatrix );
	vec4 transmitted = getIBLVolumeRefraction(
		n, v, material.roughness, material.diffuseContribution, material.specularColorBlended, material.specularF90,
		pos, modelMatrix, viewMatrix, projectionMatrix, material.dispersion, material.ior, material.thickness,
		material.attenuationColor, material.attenuationDistance );
	material.transmissionAlpha = mix( material.transmissionAlpha, transmitted.a, material.transmission );
	totalDiffuse = mix( totalDiffuse, transmitted.rgb, material.transmission );
#endif`,J4=`#ifdef USE_TRANSMISSION
	uniform float transmission;
	uniform float thickness;
	uniform float attenuationDistance;
	uniform vec3 attenuationColor;
	#ifdef USE_TRANSMISSIONMAP
		uniform sampler2D transmissionMap;
	#endif
	#ifdef USE_THICKNESSMAP
		uniform sampler2D thicknessMap;
	#endif
	uniform vec2 transmissionSamplerSize;
	uniform sampler2D transmissionSamplerMap;
	uniform mat4 modelMatrix;
	uniform mat4 projectionMatrix;
	varying vec3 vWorldPosition;
	float w0( float a ) {
		return ( 1.0 / 6.0 ) * ( a * ( a * ( - a + 3.0 ) - 3.0 ) + 1.0 );
	}
	float w1( float a ) {
		return ( 1.0 / 6.0 ) * ( a *  a * ( 3.0 * a - 6.0 ) + 4.0 );
	}
	float w2( float a ){
		return ( 1.0 / 6.0 ) * ( a * ( a * ( - 3.0 * a + 3.0 ) + 3.0 ) + 1.0 );
	}
	float w3( float a ) {
		return ( 1.0 / 6.0 ) * ( a * a * a );
	}
	float g0( float a ) {
		return w0( a ) + w1( a );
	}
	float g1( float a ) {
		return w2( a ) + w3( a );
	}
	float h0( float a ) {
		return - 1.0 + w1( a ) / ( w0( a ) + w1( a ) );
	}
	float h1( float a ) {
		return 1.0 + w3( a ) / ( w2( a ) + w3( a ) );
	}
	vec4 bicubic( sampler2D tex, vec2 uv, vec4 texelSize, float lod ) {
		uv = uv * texelSize.zw + 0.5;
		vec2 iuv = floor( uv );
		vec2 fuv = fract( uv );
		float g0x = g0( fuv.x );
		float g1x = g1( fuv.x );
		float h0x = h0( fuv.x );
		float h1x = h1( fuv.x );
		float h0y = h0( fuv.y );
		float h1y = h1( fuv.y );
		vec2 p0 = ( vec2( iuv.x + h0x, iuv.y + h0y ) - 0.5 ) * texelSize.xy;
		vec2 p1 = ( vec2( iuv.x + h1x, iuv.y + h0y ) - 0.5 ) * texelSize.xy;
		vec2 p2 = ( vec2( iuv.x + h0x, iuv.y + h1y ) - 0.5 ) * texelSize.xy;
		vec2 p3 = ( vec2( iuv.x + h1x, iuv.y + h1y ) - 0.5 ) * texelSize.xy;
		return g0( fuv.y ) * ( g0x * textureLod( tex, p0, lod ) + g1x * textureLod( tex, p1, lod ) ) +
			g1( fuv.y ) * ( g0x * textureLod( tex, p2, lod ) + g1x * textureLod( tex, p3, lod ) );
	}
	vec4 textureBicubic( sampler2D sampler, vec2 uv, float lod ) {
		vec2 fLodSize = vec2( textureSize( sampler, int( lod ) ) );
		vec2 cLodSize = vec2( textureSize( sampler, int( lod + 1.0 ) ) );
		vec2 fLodSizeInv = 1.0 / fLodSize;
		vec2 cLodSizeInv = 1.0 / cLodSize;
		vec4 fSample = bicubic( sampler, uv, vec4( fLodSizeInv, fLodSize ), floor( lod ) );
		vec4 cSample = bicubic( sampler, uv, vec4( cLodSizeInv, cLodSize ), ceil( lod ) );
		return mix( fSample, cSample, fract( lod ) );
	}
	vec3 getVolumeTransmissionRay( const in vec3 n, const in vec3 v, const in float thickness, const in float ior, const in mat4 modelMatrix ) {
		vec3 refractionVector = refract( - v, normalize( n ), 1.0 / ior );
		vec3 modelScale;
		modelScale.x = length( vec3( modelMatrix[ 0 ].xyz ) );
		modelScale.y = length( vec3( modelMatrix[ 1 ].xyz ) );
		modelScale.z = length( vec3( modelMatrix[ 2 ].xyz ) );
		return normalize( refractionVector ) * thickness * modelScale;
	}
	float applyIorToRoughness( const in float roughness, const in float ior ) {
		return roughness * clamp( ior * 2.0 - 2.0, 0.0, 1.0 );
	}
	vec4 getTransmissionSample( const in vec2 fragCoord, const in float roughness, const in float ior ) {
		float lod = log2( transmissionSamplerSize.x ) * applyIorToRoughness( roughness, ior );
		return textureBicubic( transmissionSamplerMap, fragCoord.xy, lod );
	}
	vec3 volumeAttenuation( const in float transmissionDistance, const in vec3 attenuationColor, const in float attenuationDistance ) {
		if ( isinf( attenuationDistance ) ) {
			return vec3( 1.0 );
		} else {
			vec3 attenuationCoefficient = -log( attenuationColor ) / attenuationDistance;
			vec3 transmittance = exp( - attenuationCoefficient * transmissionDistance );			return transmittance;
		}
	}
	vec4 getIBLVolumeRefraction( const in vec3 n, const in vec3 v, const in float roughness, const in vec3 diffuseColor,
		const in vec3 specularColor, const in float specularF90, const in vec3 position, const in mat4 modelMatrix,
		const in mat4 viewMatrix, const in mat4 projMatrix, const in float dispersion, const in float ior, const in float thickness,
		const in vec3 attenuationColor, const in float attenuationDistance ) {
		vec4 transmittedLight;
		vec3 transmittance;
		#ifdef USE_DISPERSION
			float halfSpread = ( ior - 1.0 ) * 0.025 * dispersion;
			vec3 iors = vec3( ior - halfSpread, ior, ior + halfSpread );
			for ( int i = 0; i < 3; i ++ ) {
				vec3 transmissionRay = getVolumeTransmissionRay( n, v, thickness, iors[ i ], modelMatrix );
				vec3 refractedRayExit = position + transmissionRay;
				vec4 ndcPos = projMatrix * viewMatrix * vec4( refractedRayExit, 1.0 );
				vec2 refractionCoords = ndcPos.xy / ndcPos.w;
				refractionCoords += 1.0;
				refractionCoords /= 2.0;
				vec4 transmissionSample = getTransmissionSample( refractionCoords, roughness, iors[ i ] );
				transmittedLight[ i ] = transmissionSample[ i ];
				transmittedLight.a += transmissionSample.a;
				transmittance[ i ] = diffuseColor[ i ] * volumeAttenuation( length( transmissionRay ), attenuationColor, attenuationDistance )[ i ];
			}
			transmittedLight.a /= 3.0;
		#else
			vec3 transmissionRay = getVolumeTransmissionRay( n, v, thickness, ior, modelMatrix );
			vec3 refractedRayExit = position + transmissionRay;
			vec4 ndcPos = projMatrix * viewMatrix * vec4( refractedRayExit, 1.0 );
			vec2 refractionCoords = ndcPos.xy / ndcPos.w;
			refractionCoords += 1.0;
			refractionCoords /= 2.0;
			transmittedLight = getTransmissionSample( refractionCoords, roughness, ior );
			transmittance = diffuseColor * volumeAttenuation( length( transmissionRay ), attenuationColor, attenuationDistance );
		#endif
		vec3 attenuatedColor = transmittance * transmittedLight.rgb;
		vec3 F = EnvironmentBRDF( n, v, specularColor, specularF90, roughness );
		float transmittanceFactor = ( transmittance.r + transmittance.g + transmittance.b ) / 3.0;
		return vec4( ( 1.0 - F ) * attenuatedColor, 1.0 - ( 1.0 - transmittedLight.a ) * transmittanceFactor );
	}
#endif`,K4=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
	varying vec2 vUv;
#endif
#ifdef USE_MAP
	varying vec2 vMapUv;
#endif
#ifdef USE_ALPHAMAP
	varying vec2 vAlphaMapUv;
#endif
#ifdef USE_LIGHTMAP
	varying vec2 vLightMapUv;
#endif
#ifdef USE_AOMAP
	varying vec2 vAoMapUv;
#endif
#ifdef USE_BUMPMAP
	varying vec2 vBumpMapUv;
#endif
#ifdef USE_NORMALMAP
	varying vec2 vNormalMapUv;
#endif
#ifdef USE_EMISSIVEMAP
	varying vec2 vEmissiveMapUv;
#endif
#ifdef USE_METALNESSMAP
	varying vec2 vMetalnessMapUv;
#endif
#ifdef USE_ROUGHNESSMAP
	varying vec2 vRoughnessMapUv;
#endif
#ifdef USE_DIFFUSE_ROUGHNESSMAP
	varying vec2 vDiffuseRoughnessMapUv;
#endif
#ifdef USE_ANISOTROPYMAP
	varying vec2 vAnisotropyMapUv;
#endif
#ifdef USE_CLEARCOATMAP
	varying vec2 vClearcoatMapUv;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	varying vec2 vClearcoatNormalMapUv;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	varying vec2 vClearcoatRoughnessMapUv;
#endif
#ifdef USE_IRIDESCENCEMAP
	varying vec2 vIridescenceMapUv;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	varying vec2 vIridescenceThicknessMapUv;
#endif
#ifdef USE_SHEEN_COLORMAP
	varying vec2 vSheenColorMapUv;
#endif
#ifdef USE_SHEEN_ROUGHNESSMAP
	varying vec2 vSheenRoughnessMapUv;
#endif
#ifdef USE_SPECULARMAP
	varying vec2 vSpecularMapUv;
#endif
#ifdef USE_SPECULAR_COLORMAP
	varying vec2 vSpecularColorMapUv;
#endif
#ifdef USE_SPECULAR_INTENSITYMAP
	varying vec2 vSpecularIntensityMapUv;
#endif
#ifdef USE_TRANSMISSIONMAP
	uniform mat3 transmissionMapTransform;
	varying vec2 vTransmissionMapUv;
#endif
#ifdef USE_THICKNESSMAP
	uniform mat3 thicknessMapTransform;
	varying vec2 vThicknessMapUv;
#endif`,$4=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
	varying vec2 vUv;
#endif
#ifdef USE_MAP
	uniform mat3 mapTransform;
	varying vec2 vMapUv;
#endif
#ifdef USE_ALPHAMAP
	uniform mat3 alphaMapTransform;
	varying vec2 vAlphaMapUv;
#endif
#ifdef USE_LIGHTMAP
	uniform mat3 lightMapTransform;
	varying vec2 vLightMapUv;
#endif
#ifdef USE_AOMAP
	uniform mat3 aoMapTransform;
	varying vec2 vAoMapUv;
#endif
#ifdef USE_BUMPMAP
	uniform mat3 bumpMapTransform;
	varying vec2 vBumpMapUv;
#endif
#ifdef USE_NORMALMAP
	uniform mat3 normalMapTransform;
	varying vec2 vNormalMapUv;
#endif
#ifdef USE_DISPLACEMENTMAP
	uniform mat3 displacementMapTransform;
	varying vec2 vDisplacementMapUv;
#endif
#ifdef USE_EMISSIVEMAP
	uniform mat3 emissiveMapTransform;
	varying vec2 vEmissiveMapUv;
#endif
#ifdef USE_METALNESSMAP
	uniform mat3 metalnessMapTransform;
	varying vec2 vMetalnessMapUv;
#endif
#ifdef USE_ROUGHNESSMAP
	uniform mat3 roughnessMapTransform;
	varying vec2 vRoughnessMapUv;
#endif
#ifdef USE_DIFFUSE_ROUGHNESSMAP
	uniform mat3 diffuseRoughnessMapTransform;
	varying vec2 vDiffuseRoughnessMapUv;
#endif
#ifdef USE_ANISOTROPYMAP
	uniform mat3 anisotropyMapTransform;
	varying vec2 vAnisotropyMapUv;
#endif
#ifdef USE_CLEARCOATMAP
	uniform mat3 clearcoatMapTransform;
	varying vec2 vClearcoatMapUv;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	uniform mat3 clearcoatNormalMapTransform;
	varying vec2 vClearcoatNormalMapUv;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	uniform mat3 clearcoatRoughnessMapTransform;
	varying vec2 vClearcoatRoughnessMapUv;
#endif
#ifdef USE_SHEEN_COLORMAP
	uniform mat3 sheenColorMapTransform;
	varying vec2 vSheenColorMapUv;
#endif
#ifdef USE_SHEEN_ROUGHNESSMAP
	uniform mat3 sheenRoughnessMapTransform;
	varying vec2 vSheenRoughnessMapUv;
#endif
#ifdef USE_IRIDESCENCEMAP
	uniform mat3 iridescenceMapTransform;
	varying vec2 vIridescenceMapUv;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	uniform mat3 iridescenceThicknessMapTransform;
	varying vec2 vIridescenceThicknessMapUv;
#endif
#ifdef USE_SPECULARMAP
	uniform mat3 specularMapTransform;
	varying vec2 vSpecularMapUv;
#endif
#ifdef USE_SPECULAR_COLORMAP
	uniform mat3 specularColorMapTransform;
	varying vec2 vSpecularColorMapUv;
#endif
#ifdef USE_SPECULAR_INTENSITYMAP
	uniform mat3 specularIntensityMapTransform;
	varying vec2 vSpecularIntensityMapUv;
#endif
#ifdef USE_TRANSMISSIONMAP
	uniform mat3 transmissionMapTransform;
	varying vec2 vTransmissionMapUv;
#endif
#ifdef USE_THICKNESSMAP
	uniform mat3 thicknessMapTransform;
	varying vec2 vThicknessMapUv;
#endif`,t0=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
	vUv = vec3( uv, 1 ).xy;
#endif
#ifdef USE_MAP
	vMapUv = ( mapTransform * vec3( MAP_UV, 1 ) ).xy;
#endif
#ifdef USE_ALPHAMAP
	vAlphaMapUv = ( alphaMapTransform * vec3( ALPHAMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_LIGHTMAP
	vLightMapUv = ( lightMapTransform * vec3( LIGHTMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_AOMAP
	vAoMapUv = ( aoMapTransform * vec3( AOMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_BUMPMAP
	vBumpMapUv = ( bumpMapTransform * vec3( BUMPMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_NORMALMAP
	vNormalMapUv = ( normalMapTransform * vec3( NORMALMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_DISPLACEMENTMAP
	vDisplacementMapUv = ( displacementMapTransform * vec3( DISPLACEMENTMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_EMISSIVEMAP
	vEmissiveMapUv = ( emissiveMapTransform * vec3( EMISSIVEMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_METALNESSMAP
	vMetalnessMapUv = ( metalnessMapTransform * vec3( METALNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_ROUGHNESSMAP
	vRoughnessMapUv = ( roughnessMapTransform * vec3( ROUGHNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_DIFFUSE_ROUGHNESSMAP
	vDiffuseRoughnessMapUv = ( diffuseRoughnessMapTransform * vec3( DIFFUSE_ROUGHNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_ANISOTROPYMAP
	vAnisotropyMapUv = ( anisotropyMapTransform * vec3( ANISOTROPYMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_CLEARCOATMAP
	vClearcoatMapUv = ( clearcoatMapTransform * vec3( CLEARCOATMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	vClearcoatNormalMapUv = ( clearcoatNormalMapTransform * vec3( CLEARCOAT_NORMALMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	vClearcoatRoughnessMapUv = ( clearcoatRoughnessMapTransform * vec3( CLEARCOAT_ROUGHNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_IRIDESCENCEMAP
	vIridescenceMapUv = ( iridescenceMapTransform * vec3( IRIDESCENCEMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	vIridescenceThicknessMapUv = ( iridescenceThicknessMapTransform * vec3( IRIDESCENCE_THICKNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SHEEN_COLORMAP
	vSheenColorMapUv = ( sheenColorMapTransform * vec3( SHEEN_COLORMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SHEEN_ROUGHNESSMAP
	vSheenRoughnessMapUv = ( sheenRoughnessMapTransform * vec3( SHEEN_ROUGHNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SPECULARMAP
	vSpecularMapUv = ( specularMapTransform * vec3( SPECULARMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SPECULAR_COLORMAP
	vSpecularColorMapUv = ( specularColorMapTransform * vec3( SPECULAR_COLORMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SPECULAR_INTENSITYMAP
	vSpecularIntensityMapUv = ( specularIntensityMapTransform * vec3( SPECULAR_INTENSITYMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_TRANSMISSIONMAP
	vTransmissionMapUv = ( transmissionMapTransform * vec3( TRANSMISSIONMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_THICKNESSMAP
	vThicknessMapUv = ( thicknessMapTransform * vec3( THICKNESSMAP_UV, 1 ) ).xy;
#endif`,e0=`#if defined( USE_ENVMAP ) || defined( DISTANCE ) || defined ( USE_SHADOWMAP ) || defined ( USE_TRANSMISSION ) || NUM_SPOT_LIGHT_COORDS > 0
	vec4 worldPosition = vec4( transformed, 1.0 );
	#ifdef USE_BATCHING
		worldPosition = batchingMatrix * worldPosition;
	#endif
	#ifdef USE_INSTANCING
		worldPosition = instanceMatrix * worldPosition;
	#endif
	worldPosition = modelMatrix * worldPosition;
#endif`;const n0=`varying vec2 vUv;
uniform mat3 uvTransform;
void main() {
	vUv = ( uvTransform * vec3( uv, 1 ) ).xy;
	gl_Position = vec4( position.xy, 1.0, 1.0 );
}`,i0=`uniform sampler2D t2D;
uniform float backgroundIntensity;
varying vec2 vUv;
void main() {
	vec4 texColor = texture2D( t2D, vUv );
	#ifdef DECODE_VIDEO_TEXTURE
		texColor = vec4( mix( pow( texColor.rgb * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), texColor.rgb * 0.0773993808, vec3( lessThanEqual( texColor.rgb, vec3( 0.04045 ) ) ) ), texColor.w );
	#endif
	texColor.rgb *= backgroundIntensity;
	gl_FragColor = texColor;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,s0=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
	gl_Position.z = gl_Position.w;
}`,a0=`uniform float backgroundBlurriness;
uniform float backgroundIntensity;
uniform mat3 backgroundRotation;
varying vec3 vWorldDirection;
#include <envmap_common_pars_fragment>
void main() {
	#ifdef ENVMAP_TYPE_PMREM
		vec4 texColor = textureLod( envMap, backgroundRotation * vWorldDirection, roughnessToMip( backgroundBlurriness ) );
	#else
		vec4 texColor = textureCube( envMap, backgroundRotation * vWorldDirection );
	#endif
	texColor.rgb *= backgroundIntensity;
	gl_FragColor = texColor;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,r0=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
	gl_Position.z = gl_Position.w;
}`,o0=`uniform samplerCube tCube;
uniform float tFlip;
uniform float opacity;
varying vec3 vWorldDirection;
void main() {
	vec4 texColor = textureCube( tCube, vec3( tFlip * vWorldDirection.x, vWorldDirection.yz ) );
	gl_FragColor = texColor;
	gl_FragColor.a *= opacity;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,l0=`#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
varying vec2 vHighPrecisionZW;
void main() {
	#include <uv_vertex>
	#include <batching_vertex>
	#include <skinbase_vertex>
	#include <morphinstance_vertex>
	#ifdef USE_DISPLACEMENTMAP
		#include <beginnormal_vertex>
		#include <morphnormal_vertex>
		#include <skinnormal_vertex>
	#endif
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vHighPrecisionZW = gl_Position.zw;
}`,d0=`#if DEPTH_PACKING == 3200
	uniform float opacity;
#endif
#include <common>
#include <packing>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
varying vec2 vHighPrecisionZW;
void main() {
	vec4 diffuseColor = vec4( 1.0 );
	#include <clipping_planes_fragment>
	#if DEPTH_PACKING == 3200
		diffuseColor.a = opacity;
	#endif
	#include <map_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <logdepthbuf_fragment>
	#ifdef USE_REVERSED_DEPTH_BUFFER
		float fragCoordZ = vHighPrecisionZW[ 0 ] / vHighPrecisionZW[ 1 ];
	#else
		float fragCoordZ = 0.5 * vHighPrecisionZW[ 0 ] / vHighPrecisionZW[ 1 ] + 0.5;
	#endif
	#if DEPTH_PACKING == 3200
		gl_FragColor = vec4( vec3( 1.0 - fragCoordZ ), opacity );
	#elif DEPTH_PACKING == 3201
		gl_FragColor = packDepthToRGBA( fragCoordZ );
	#elif DEPTH_PACKING == 3202
		gl_FragColor = vec4( packDepthToRGB( fragCoordZ ), 1.0 );
	#elif DEPTH_PACKING == 3203
		gl_FragColor = vec4( packDepthToRG( fragCoordZ ), 0.0, 1.0 );
	#endif
}`,h0=`#define DISTANCE
varying vec3 vWorldPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <batching_vertex>
	#include <skinbase_vertex>
	#include <morphinstance_vertex>
	#ifdef USE_DISPLACEMENTMAP
		#include <beginnormal_vertex>
		#include <morphnormal_vertex>
		#include <skinnormal_vertex>
	#endif
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <worldpos_vertex>
	#include <clipping_planes_vertex>
	vWorldPosition = worldPosition.xyz;
}`,c0=`#define DISTANCE
uniform vec3 referencePosition;
uniform float nearDistance;
uniform float farDistance;
varying vec3 vWorldPosition;
#include <common>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( 1.0 );
	#include <clipping_planes_fragment>
	#include <map_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	float dist = length( vWorldPosition - referencePosition );
	dist = ( dist - nearDistance ) / ( farDistance - nearDistance );
	dist = saturate( dist );
	gl_FragColor = vec4( dist, 0.0, 0.0, 1.0 );
}`,u0=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
}`,p0=`uniform sampler2D tEquirect;
varying vec3 vWorldDirection;
#include <common>
void main() {
	vec3 direction = normalize( vWorldDirection );
	vec2 sampleUV = equirectUv( direction );
	gl_FragColor = texture2D( tEquirect, sampleUV );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,m0=`uniform float scale;
attribute float lineDistance;
varying float vLineDistance;
#include <common>
#include <uv_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	vLineDistance = scale * lineDistance;
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <fog_vertex>
}`,f0=`uniform vec3 diffuse;
uniform float opacity;
uniform float dashSize;
uniform float totalSize;
varying float vLineDistance;
#include <common>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	if ( mod( vLineDistance, totalSize ) > dashSize ) {
		discard;
	}
	vec3 outgoingLight = vec3( 0.0 );
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	outgoingLight = diffuseColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
}`,T0=`#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <envmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#if defined ( USE_ENVMAP ) || defined ( USE_SKINNING )
		#include <beginnormal_vertex>
		#include <morphnormal_vertex>
		#include <skinbase_vertex>
		#include <skinnormal_vertex>
		#include <defaultnormal_vertex>
	#endif
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <worldpos_vertex>
	#include <envmap_vertex>
	#include <fog_vertex>
}`,Q0=`uniform vec3 diffuse;
uniform float opacity;
#ifndef FLAT_SHADED
	varying vec3 vNormal;
#endif
#include <common>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_pars_fragment>
#include <fog_pars_fragment>
#include <specularmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <specularmap_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	#ifdef USE_LIGHTMAP
		vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );
		reflectedLight.indirectDiffuse += lightMapTexel.rgb * lightMapIntensity * RECIPROCAL_PI;
	#else
		reflectedLight.indirectDiffuse += vec3( 1.0 );
	#endif
	#include <aomap_fragment>
	reflectedLight.indirectDiffuse *= diffuseColor.rgb;
	vec3 outgoingLight = reflectedLight.indirectDiffuse;
	#include <envmap_fragment>
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,g0=`#define LAMBERT
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <envmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <envmap_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,x0=`#define LAMBERT
uniform vec3 diffuse;
uniform vec3 emissive;
uniform float opacity;
#include <common>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_pars_fragment>
#include <envmap_physical_pars_fragment>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_lambert_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <specularmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <specularmap_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_lambert_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;
	#include <envmap_fragment>
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,_0=`#define MATCAP
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <color_pars_vertex>
#include <displacementmap_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <fog_vertex>
	vViewPosition = - mvPosition.xyz;
}`,v0=`#define MATCAP
uniform vec3 diffuse;
uniform float opacity;
uniform sampler2D matcap;
varying vec3 vViewPosition;
#include <common>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <fog_pars_fragment>
#include <normal_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	vec3 viewDir = normalize( vViewPosition );
	vec3 x = normalize( vec3( viewDir.z, 0.0, - viewDir.x ) );
	vec3 y = cross( viewDir, x );
	vec2 uv = vec2( dot( x, normal ), dot( y, normal ) ) * 0.495 + 0.5;
	#ifdef USE_MATCAP
		vec4 matcapColor = texture2D( matcap, uv );
	#else
		vec4 matcapColor = vec4( vec3( mix( 0.2, 0.8, uv.y ) ), 1.0 );
	#endif
	vec3 outgoingLight = diffuseColor.rgb * matcapColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,w0=`#define NORMAL
#if defined( FLAT_SHADED ) || defined( USE_BUMPMAP ) || defined( USE_NORMALMAP_TANGENTSPACE )
	varying vec3 vViewPosition;
#endif
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphinstance_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
#if defined( FLAT_SHADED ) || defined( USE_BUMPMAP ) || defined( USE_NORMALMAP_TANGENTSPACE )
	vViewPosition = - mvPosition.xyz;
#endif
}`,y0=`#define NORMAL
uniform float opacity;
#if defined( FLAT_SHADED ) || defined( USE_BUMPMAP ) || defined( USE_NORMALMAP_TANGENTSPACE )
	varying vec3 vViewPosition;
#endif
#include <uv_pars_fragment>
#include <normal_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( 0.0, 0.0, 0.0, opacity );
	#include <clipping_planes_fragment>
	#include <logdepthbuf_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	gl_FragColor = vec4( normalize( normal ) * 0.5 + 0.5, diffuseColor.a );
	#ifdef OPAQUE
		gl_FragColor.a = 1.0;
	#endif
}`,M0=`#define PHONG
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <envmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphinstance_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <envmap_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,E0=`#define PHONG
uniform vec3 diffuse;
uniform vec3 emissive;
uniform vec3 specular;
uniform float shininess;
uniform float opacity;
#include <common>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_pars_fragment>
#include <envmap_physical_pars_fragment>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_phong_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <specularmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <specularmap_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_phong_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + reflectedLight.directSpecular + reflectedLight.indirectSpecular + totalEmissiveRadiance;
	#include <envmap_fragment>
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,b0=`#define STANDARD
varying vec3 vViewPosition;
#ifdef USE_TRANSMISSION
	varying vec3 vWorldPosition;
#endif
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
#ifdef USE_TRANSMISSION
	vWorldPosition = worldPosition.xyz;
#endif
}`,k0=`#define STANDARD
#ifdef PHYSICAL
	#define IOR
	#define USE_SPECULAR
#endif
uniform vec3 diffuse;
uniform vec3 emissive;
uniform float roughness;
uniform float metalness;
uniform float opacity;
#ifdef IOR
	uniform float ior;
#endif
#ifdef USE_SPECULAR
	uniform float specularIntensity;
	uniform vec3 specularColor;
	#ifdef USE_SPECULAR_COLORMAP
		uniform sampler2D specularColorMap;
	#endif
	#ifdef USE_SPECULAR_INTENSITYMAP
		uniform sampler2D specularIntensityMap;
	#endif
#endif
#ifdef USE_CLEARCOAT
	uniform float clearcoat;
	uniform float clearcoatRoughness;
#endif
#ifdef USE_DIFFUSE_ROUGHNESS
	uniform float diffuseRoughness;
	#ifdef USE_DIFFUSE_ROUGHNESSMAP
		uniform sampler2D diffuseRoughnessMap;
	#endif
#endif
#ifdef USE_DISPERSION
	uniform float dispersion;
#endif
#ifdef USE_RETROREFLECTION
	uniform float retroreflectivity;
#endif
#ifdef USE_IRIDESCENCE
	uniform float iridescence;
	uniform float iridescenceIOR;
	uniform float iridescenceThicknessMinimum;
	uniform float iridescenceThicknessMaximum;
#endif
#ifdef USE_SHEEN
	uniform vec3 sheenColor;
	uniform float sheenRoughness;
	#ifdef USE_SHEEN_COLORMAP
		uniform sampler2D sheenColorMap;
	#endif
	#ifdef USE_SHEEN_ROUGHNESSMAP
		uniform sampler2D sheenRoughnessMap;
	#endif
#endif
#ifdef USE_ANISOTROPY
	uniform vec2 anisotropyVector;
	#ifdef USE_ANISOTROPYMAP
		uniform sampler2D anisotropyMap;
	#endif
#endif
varying vec3 vViewPosition;
#include <common>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <iridescence_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_physical_pars_fragment>
#include <fog_pars_fragment>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_physical_pars_fragment>
#include <transmission_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <clearcoat_pars_fragment>
#include <iridescence_pars_fragment>
#include <roughnessmap_pars_fragment>
#include <metalnessmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <roughnessmap_fragment>
	#include <metalnessmap_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <clearcoat_normal_fragment_begin>
	#include <clearcoat_normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_physical_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 totalDiffuse = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse;
	vec3 totalSpecular = reflectedLight.directSpecular + reflectedLight.indirectSpecular;
	#include <transmission_fragment>
	vec3 outgoingLight = totalDiffuse + totalSpecular + totalEmissiveRadiance;
	#ifdef USE_SHEEN
 
		outgoingLight = outgoingLight + sheenSpecularDirect + sheenSpecularIndirect;
 
 	#endif
	#ifdef USE_CLEARCOAT
		float dotNVcc = saturate( dot( geometryClearcoatNormal, geometryViewDir ) );
		vec3 Fcc = F_Schlick( material.clearcoatF0, material.clearcoatF90, dotNVcc );
		outgoingLight = outgoingLight * ( 1.0 - material.clearcoat * Fcc ) + ( clearcoatSpecularDirect + clearcoatSpecularIndirect ) * material.clearcoat;
	#endif
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,S0=`#define TOON
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,A0=`#define TOON
uniform vec3 diffuse;
uniform vec3 emissive;
uniform float opacity;
#include <common>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <gradientmap_pars_fragment>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_toon_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_toon_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,C0=`uniform float size;
uniform float scale;
#include <common>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
#ifdef USE_POINTS_UV
	varying vec2 vUv;
	uniform mat3 uvTransform;
#endif
void main() {
	#ifdef USE_POINTS_UV
		vUv = ( uvTransform * vec3( uv, 1 ) ).xy;
	#endif
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <project_vertex>
	gl_PointSize = size;
	#ifdef USE_SIZEATTENUATION
		bool isPerspective = isPerspectiveMatrix( projectionMatrix );
		if ( isPerspective ) gl_PointSize *= ( scale / - mvPosition.z );
	#endif
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <worldpos_vertex>
	#include <fog_vertex>
}`,L0=`uniform vec3 diffuse;
uniform float opacity;
#include <common>
#include <color_pars_fragment>
#include <map_particle_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	vec3 outgoingLight = vec3( 0.0 );
	#include <logdepthbuf_fragment>
	#include <map_particle_fragment>
	#include <color_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	outgoingLight = diffuseColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
}`,R0=`#include <common>
#include <batching_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <shadowmap_pars_vertex>
void main() {
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphinstance_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <worldpos_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,D0=`uniform vec3 color;
uniform float opacity;
#include <common>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <logdepthbuf_pars_fragment>
#include <shadowmap_pars_fragment>
#include <shadowmask_pars_fragment>
void main() {
	#include <logdepthbuf_fragment>
	gl_FragColor = vec4( color, opacity * ( 1.0 - getShadowMask() ) );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
}`,H0=`uniform float rotation;
uniform vec2 center;
#include <common>
#include <uv_pars_vertex>
#include <fog_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	vec4 mvPosition = modelViewMatrix[ 3 ];
	vec2 scale = vec2( length( modelMatrix[ 0 ].xyz ), length( modelMatrix[ 1 ].xyz ) );
	#ifndef USE_SIZEATTENUATION
		bool isPerspective = isPerspectiveMatrix( projectionMatrix );
		if ( isPerspective ) scale *= - mvPosition.z;
	#endif
	vec2 alignedPosition = ( position.xy - ( center - vec2( 0.5 ) ) ) * scale;
	vec2 rotatedPosition;
	rotatedPosition.x = cos( rotation ) * alignedPosition.x - sin( rotation ) * alignedPosition.y;
	rotatedPosition.y = sin( rotation ) * alignedPosition.x + cos( rotation ) * alignedPosition.y;
	mvPosition.xy += rotatedPosition;
	gl_Position = projectionMatrix * mvPosition;
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <fog_vertex>
}`,F0=`uniform vec3 diffuse;
uniform float opacity;
#include <common>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	vec3 outgoingLight = vec3( 0.0 );
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	outgoingLight = diffuseColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
}`,jt={alphahash_fragment:il,alphahash_pars_fragment:sl,alphamap_fragment:al,alphamap_pars_fragment:rl,alphatest_fragment:ol,alphatest_pars_fragment:ll,aomap_fragment:dl,aomap_pars_fragment:hl,batching_pars_vertex:cl,batching_vertex:ul,begin_vertex:pl,beginnormal_vertex:ml,bsdfs:fl,iridescence_fragment:Tl,bumpmap_pars_fragment:Ql,clipping_planes_fragment:gl,clipping_planes_pars_fragment:xl,clipping_planes_pars_vertex:_l,clipping_planes_vertex:vl,color_fragment:wl,color_pars_fragment:yl,color_pars_vertex:Ml,color_vertex:El,common:bl,defaultnormal_vertex:kl,displacementmap_pars_vertex:Sl,displacementmap_vertex:Al,emissivemap_fragment:Cl,emissivemap_pars_fragment:Ll,colorspace_fragment:Rl,colorspace_pars_fragment:Dl,envmap_fragment:Hl,envmap_common_pars_fragment:Fl,envmap_pars_fragment:Pl,envmap_pars_vertex:Il,envmap_physical_pars_fragment:ql,envmap_vertex:Nl,fog_vertex:Vl,fog_pars_vertex:Ul,fog_fragment:Bl,fog_pars_fragment:Ol,gradientmap_pars_fragment:zl,lightmap_pars_fragment:Gl,lights_lambert_fragment:Zl,lights_lambert_pars_fragment:Wl,lights_pars_begin:Xl,lights_toon_fragment:jl,lights_toon_pars_fragment:Yl,lights_phong_fragment:Jl,lights_phong_pars_fragment:Kl,lights_physical_fragment:$l,lights_physical_pars_fragment:t4,lights_fragment_begin:e4,lights_fragment_maps:n4,lights_fragment_end:i4,lightprobes_pars_fragment:s4,logdepthbuf_fragment:a4,logdepthbuf_pars_fragment:r4,logdepthbuf_pars_vertex:o4,logdepthbuf_vertex:l4,map_fragment:d4,map_pars_fragment:h4,map_particle_fragment:c4,map_particle_pars_fragment:u4,metalnessmap_fragment:p4,metalnessmap_pars_fragment:m4,morphinstance_vertex:f4,morphcolor_vertex:T4,morphnormal_vertex:Q4,morphtarget_pars_vertex:g4,morphtarget_vertex:x4,normal_fragment_begin:_4,normal_fragment_maps:v4,normal_pars_fragment:w4,normal_pars_vertex:y4,normal_vertex:M4,normalmap_pars_fragment:E4,clearcoat_normal_fragment_begin:b4,clearcoat_normal_fragment_maps:k4,clearcoat_pars_fragment:S4,iridescence_pars_fragment:A4,opaque_fragment:C4,packing:L4,premultiplied_alpha_fragment:R4,project_vertex:D4,dithering_fragment:H4,dithering_pars_fragment:F4,roughnessmap_fragment:P4,roughnessmap_pars_fragment:I4,shadowmap_pars_fragment:N4,shadowmap_pars_vertex:V4,shadowmap_vertex:U4,shadowmask_pars_fragment:B4,skinbase_vertex:O4,skinning_pars_vertex:z4,skinning_vertex:G4,skinnormal_vertex:Z4,specularmap_fragment:W4,specularmap_pars_fragment:X4,tonemapping_fragment:q4,tonemapping_pars_fragment:j4,transmission_fragment:Y4,transmission_pars_fragment:J4,uv_pars_fragment:K4,uv_pars_vertex:$4,uv_vertex:t0,worldpos_vertex:e0,background_vert:n0,background_frag:i0,backgroundCube_vert:s0,backgroundCube_frag:a0,cube_vert:r0,cube_frag:o0,depth_vert:l0,depth_frag:d0,distance_vert:h0,distance_frag:c0,equirect_vert:u0,equirect_frag:p0,linedashed_vert:m0,linedashed_frag:f0,meshbasic_vert:T0,meshbasic_frag:Q0,meshlambert_vert:g0,meshlambert_frag:x0,meshmatcap_vert:_0,meshmatcap_frag:v0,meshnormal_vert:w0,meshnormal_frag:y0,meshphong_vert:M0,meshphong_frag:E0,meshphysical_vert:b0,meshphysical_frag:k0,meshtoon_vert:S0,meshtoon_frag:A0,points_vert:C0,points_frag:L0,shadow_vert:R0,shadow_frag:D0,sprite_vert:H0,sprite_frag:F0},wt={common:{diffuse:{value:new $t(16777215)},opacity:{value:1},map:{value:null},mapTransform:{value:new Ot},alphaMap:{value:null},alphaMapTransform:{value:new Ot},alphaTest:{value:0}},specularmap:{specularMap:{value:null},specularMapTransform:{value:new Ot}},envmap:{envMap:{value:null},envMapRotation:{value:new Ot},reflectivity:{value:1},ior:{value:1.5},refractionRatio:{value:.98},dfgLUT:{value:null}},aomap:{aoMap:{value:null},aoMapIntensity:{value:1},aoMapTransform:{value:new Ot}},lightmap:{lightMap:{value:null},lightMapIntensity:{value:1},lightMapTransform:{value:new Ot}},bumpmap:{bumpMap:{value:null},bumpMapTransform:{value:new Ot},bumpScale:{value:1}},normalmap:{normalMap:{value:null},normalMapTransform:{value:new Ot},normalScale:{value:new Wt(1,1)}},displacementmap:{displacementMap:{value:null},displacementMapTransform:{value:new Ot},displacementScale:{value:1},displacementBias:{value:0}},emissivemap:{emissiveMap:{value:null},emissiveMapTransform:{value:new Ot}},metalnessmap:{metalnessMap:{value:null},metalnessMapTransform:{value:new Ot}},roughnessmap:{roughnessMap:{value:null},roughnessMapTransform:{value:new Ot}},gradientmap:{gradientMap:{value:null}},fog:{fogDensity:{value:25e-5},fogNear:{value:1},fogFar:{value:2e3},fogColor:{value:new $t(16777215)}},lights:{ambientLightColor:{value:[]},lightProbe:{value:[]},sunLights:{value:[],properties:{direction:{},color:{}}},sunLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},sunShadowMatrix:{value:[]},sunShadowCascade:{value:[]},directionalLights:{value:[],properties:{direction:{},color:{}}},directionalLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},directionalShadowMatrix:{value:[]},spotLights:{value:[],properties:{color:{},position:{},direction:{},distance:{},coneCos:{},penumbraCos:{},decay:{}}},spotLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},spotLightMap:{value:[]},spotLightMatrix:{value:[]},pointLights:{value:[],properties:{color:{},position:{},decay:{},distance:{}}},pointLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{},shadowCameraNear:{},shadowCameraFar:{}}},pointShadowMatrix:{value:[]},hemisphereLights:{value:[],properties:{direction:{},skyColor:{},groundColor:{}}},rectAreaLights:{value:[],properties:{color:{},position:{},width:{},height:{}}},ltc_1:{value:null},ltc_2:{value:null},probesSH:{value:[]},probesMin:{value:[]},probesMax:{value:[]},probesResolution:{value:[]}},points:{diffuse:{value:new $t(16777215)},opacity:{value:1},size:{value:1},scale:{value:1},map:{value:null},alphaMap:{value:null},alphaMapTransform:{value:new Ot},alphaTest:{value:0},uvTransform:{value:new Ot}},sprite:{diffuse:{value:new $t(16777215)},opacity:{value:1},center:{value:new Wt(.5,.5)},rotation:{value:0},map:{value:null},mapTransform:{value:new Ot},alphaMap:{value:null},alphaMapTransform:{value:new Ot},alphaTest:{value:0}}},fn={basic:{uniforms:Be([wt.common,wt.specularmap,wt.envmap,wt.aomap,wt.lightmap,wt.fog]),vertexShader:jt.meshbasic_vert,fragmentShader:jt.meshbasic_frag},lambert:{uniforms:Be([wt.common,wt.specularmap,wt.envmap,wt.aomap,wt.lightmap,wt.emissivemap,wt.bumpmap,wt.normalmap,wt.displacementmap,wt.fog,wt.lights,{emissive:{value:new $t(0)},envMapIntensity:{value:1}}]),vertexShader:jt.meshlambert_vert,fragmentShader:jt.meshlambert_frag},phong:{uniforms:Be([wt.common,wt.specularmap,wt.envmap,wt.aomap,wt.lightmap,wt.emissivemap,wt.bumpmap,wt.normalmap,wt.displacementmap,wt.fog,wt.lights,{emissive:{value:new $t(0)},specular:{value:new $t(1118481)},shininess:{value:30},envMapIntensity:{value:1}}]),vertexShader:jt.meshphong_vert,fragmentShader:jt.meshphong_frag},standard:{uniforms:Be([wt.common,wt.envmap,wt.aomap,wt.lightmap,wt.emissivemap,wt.bumpmap,wt.normalmap,wt.displacementmap,wt.roughnessmap,wt.metalnessmap,wt.fog,wt.lights,{emissive:{value:new $t(0)},roughness:{value:1},metalness:{value:0},envMapIntensity:{value:1}}]),vertexShader:jt.meshphysical_vert,fragmentShader:jt.meshphysical_frag},toon:{uniforms:Be([wt.common,wt.aomap,wt.lightmap,wt.emissivemap,wt.bumpmap,wt.normalmap,wt.displacementmap,wt.gradientmap,wt.fog,wt.lights,{emissive:{value:new $t(0)}}]),vertexShader:jt.meshtoon_vert,fragmentShader:jt.meshtoon_frag},matcap:{uniforms:Be([wt.common,wt.bumpmap,wt.normalmap,wt.displacementmap,wt.fog,{matcap:{value:null}}]),vertexShader:jt.meshmatcap_vert,fragmentShader:jt.meshmatcap_frag},points:{uniforms:Be([wt.points,wt.fog]),vertexShader:jt.points_vert,fragmentShader:jt.points_frag},dashed:{uniforms:Be([wt.common,wt.fog,{scale:{value:1},dashSize:{value:1},totalSize:{value:2}}]),vertexShader:jt.linedashed_vert,fragmentShader:jt.linedashed_frag},depth:{uniforms:Be([wt.common,wt.displacementmap]),vertexShader:jt.depth_vert,fragmentShader:jt.depth_frag},normal:{uniforms:Be([wt.common,wt.bumpmap,wt.normalmap,wt.displacementmap,{opacity:{value:1}}]),vertexShader:jt.meshnormal_vert,fragmentShader:jt.meshnormal_frag},sprite:{uniforms:Be([wt.sprite,wt.fog]),vertexShader:jt.sprite_vert,fragmentShader:jt.sprite_frag},background:{uniforms:{uvTransform:{value:new Ot},t2D:{value:null},backgroundIntensity:{value:1}},vertexShader:jt.background_vert,fragmentShader:jt.background_frag},backgroundCube:{uniforms:{envMap:{value:null},backgroundBlurriness:{value:0},backgroundIntensity:{value:1},backgroundRotation:{value:new Ot}},vertexShader:jt.backgroundCube_vert,fragmentShader:jt.backgroundCube_frag},cube:{uniforms:{tCube:{value:null},tFlip:{value:-1},opacity:{value:1}},vertexShader:jt.cube_vert,fragmentShader:jt.cube_frag},equirect:{uniforms:{tEquirect:{value:null}},vertexShader:jt.equirect_vert,fragmentShader:jt.equirect_frag},distance:{uniforms:Be([wt.common,wt.displacementmap,{referencePosition:{value:new N},nearDistance:{value:1},farDistance:{value:1e3}}]),vertexShader:jt.distance_vert,fragmentShader:jt.distance_frag},shadow:{uniforms:Be([wt.lights,wt.fog,{color:{value:new $t(0)},opacity:{value:1}}]),vertexShader:jt.shadow_vert,fragmentShader:jt.shadow_frag}};fn.physical={uniforms:Be([fn.standard.uniforms,{clearcoat:{value:0},clearcoatMap:{value:null},clearcoatMapTransform:{value:new Ot},clearcoatNormalMap:{value:null},clearcoatNormalMapTransform:{value:new Ot},clearcoatNormalScale:{value:new Wt(1,1)},clearcoatRoughness:{value:0},clearcoatRoughnessMap:{value:null},clearcoatRoughnessMapTransform:{value:new Ot},diffuseRoughness:{value:0},diffuseRoughnessMap:{value:null},diffuseRoughnessMapTransform:{value:new Ot},dispersion:{value:0},retroreflectivity:{value:0},iridescence:{value:0},iridescenceMap:{value:null},iridescenceMapTransform:{value:new Ot},iridescenceIOR:{value:1.3},iridescenceThicknessMinimum:{value:100},iridescenceThicknessMaximum:{value:400},iridescenceThicknessMap:{value:null},iridescenceThicknessMapTransform:{value:new Ot},sheen:{value:0},sheenColor:{value:new $t(0)},sheenColorMap:{value:null},sheenColorMapTransform:{value:new Ot},sheenRoughness:{value:1},sheenRoughnessMap:{value:null},sheenRoughnessMapTransform:{value:new Ot},transmission:{value:0},transmissionMap:{value:null},transmissionMapTransform:{value:new Ot},transmissionSamplerSize:{value:new Wt},transmissionSamplerMap:{value:null},thickness:{value:0},thicknessMap:{value:null},thicknessMapTransform:{value:new Ot},attenuationDistance:{value:0},attenuationColor:{value:new $t(0)},specularColor:{value:new $t(1,1,1)},specularColorMap:{value:null},specularColorMapTransform:{value:new Ot},specularIntensity:{value:1},specularIntensityMap:{value:null},specularIntensityMapTransform:{value:new Ot},anisotropyVector:{value:new Wt},anisotropyMap:{value:null},anisotropyMapTransform:{value:new Ot}}]),vertexShader:jt.meshphysical_vert,fragmentShader:jt.meshphysical_frag};const Ps={r:0,b:0,g:0},P0=new pe,n3=new Ot;n3.set(-1,0,0,0,1,0,0,0,1);function I0(s,t,e,i,a,r){const o=new $t(0);let l=a===!0?0:1,h,d,p=null,T=0,u=null;function f(M){let S=M.isScene===!0?M.background:null;if(S&&S.isTexture){const E=M.backgroundBlurriness>0;S=t.get(S,E)}return S}function x(M){let S=!1;const E=f(M);E===null?m(o,l):E&&E.isColor&&(m(E,1),S=!0);const A=s.xr.getEnvironmentBlendMode();A==="additive"?e.buffers.color.setClear(0,0,0,1,r):A==="alpha-blend"&&e.buffers.color.setClear(0,0,0,0,r),(s.autoClear||S)&&(e.buffers.depth.setTest(!0),e.buffers.depth.setMask(!0),e.buffers.color.setMask(!0),s.clear(s.autoClearColor,s.autoClearDepth,s.autoClearStencil))}function w(M,S){const E=f(S);E&&E.isCubeTexture?(d===void 0&&(d=new dn(new as(1,1,1),new li({name:"BackgroundCubeMaterial",uniforms:Ii(fn.backgroundCube.uniforms),vertexShader:fn.backgroundCube.vertexShader,fragmentShader:fn.backgroundCube.fragmentShader,side:Ge,depthTest:!1,depthWrite:!1,fog:!1,allowOverride:!1})),d.geometry.deleteAttribute("normal"),d.geometry.deleteAttribute("uv"),d.onBeforeRender=function(A,k,Q){this.matrixWorld.copyPosition(Q.matrixWorld)},Object.defineProperty(d.material,"envMap",{get:function(){return this.uniforms.envMap.value}}),i.update(d)),d.material.uniforms.envMap.value=E,d.material.uniforms.backgroundBlurriness.value=S.backgroundBlurriness,d.material.uniforms.backgroundIntensity.value=S.backgroundIntensity,d.material.uniforms.backgroundRotation.value.setFromMatrix4(P0.makeRotationFromEuler(S.backgroundRotation)).transpose(),E.isRenderTargetTexture===!1&&d.material.uniforms.backgroundRotation.value.premultiply(n3),d.material.toneMapped=ee.getTransfer(E.colorSpace)!==le,(p!==E||T!==E.version||u!==s.toneMapping)&&(d.material.needsUpdate=!0,p=E,T=E.version,u=s.toneMapping),d.layers.enableAll(),M.unshift(d,d.geometry,d.material,0,0,null)):E&&E.isTexture&&(h===void 0&&(h=new dn(new oa(2,2),new li({name:"BackgroundMaterial",uniforms:Ii(fn.background.uniforms),vertexShader:fn.background.vertexShader,fragmentShader:fn.background.fragmentShader,side:Yn,depthTest:!1,depthWrite:!1,fog:!1,allowOverride:!1})),h.geometry.deleteAttribute("normal"),Object.defineProperty(h.material,"map",{get:function(){return this.uniforms.t2D.value}}),i.update(h)),h.material.uniforms.t2D.value=E,h.material.uniforms.backgroundIntensity.value=S.backgroundIntensity,h.material.toneMapped=ee.getTransfer(E.colorSpace)!==le,E.matrixAutoUpdate===!0&&E.updateMatrix(),h.material.uniforms.uvTransform.value.copy(E.matrix),(p!==E||T!==E.version||u!==s.toneMapping)&&(h.material.needsUpdate=!0,p=E,T=E.version,u=s.toneMapping),h.layers.enableAll(),M.unshift(h,h.geometry,h.material,0,0,null))}function m(M,S){M.getRGB(Ps,Jr(s)),e.buffers.color.setClear(Ps.r,Ps.g,Ps.b,S,r)}function c(){d!==void 0&&(d.geometry.dispose(),d.material.dispose(),d=void 0),h!==void 0&&(h.geometry.dispose(),h.material.dispose(),h=void 0)}return{getClearColor:function(){return o},setClearColor:function(M,S=1){o.set(M),l=S,m(o,l)},getClearAlpha:function(){return l},setClearAlpha:function(M){l=M,m(o,l)},render:x,addToRenderList:w,dispose:c}}function N0(s,t){const e=s.getParameter(s.MAX_VERTEX_ATTRIBS),i={},a=u(null);let r=a,o=!1;function l(H,P,z,L,G){let q=!1;const O=T(H,L,z,P);r!==O&&(r=O,d(r.object)),q=f(H,L,z,G),q&&x(H,L,z,G),G!==null&&t.update(G,s.ELEMENT_ARRAY_BUFFER),(q||o)&&(o=!1,E(H,P,z,L),G!==null&&s.bindBuffer(s.ELEMENT_ARRAY_BUFFER,t.get(G).buffer))}function h(){return s.createVertexArray()}function d(H){return s.bindVertexArray(H)}function p(H){return s.deleteVertexArray(H)}function T(H,P,z,L){const G=L.wireframe===!0;let q=i[P.id];q===void 0&&(q={},i[P.id]=q);const O=H.isInstancedMesh===!0?H.id:0;let rt=q[O];rt===void 0&&(rt={},q[O]=rt);let W=rt[z.id];W===void 0&&(W={},rt[z.id]=W);let X=W[G];return X===void 0&&(X=u(h()),W[G]=X),X}function u(H){const P=[],z=[],L=[];for(let G=0;G<e;G++)P[G]=0,z[G]=0,L[G]=0;return{geometry:null,program:null,wireframe:!1,newAttributes:P,enabledAttributes:z,attributeDivisors:L,object:H,attributes:{},index:null}}function f(H,P,z,L){const G=r.attributes,q=P.attributes;let O=0;const rt=z.getAttributes();for(const W in rt)if(rt[W].location>=0){const st=G[W];let Mt=q[W];if(Mt===void 0&&(W==="instanceMatrix"&&H.instanceMatrix&&(Mt=H.instanceMatrix),W==="instanceColor"&&H.instanceColor&&(Mt=H.instanceColor)),st===void 0||st.attribute!==Mt||Mt&&st.data!==Mt.data)return!0;O++}return r.attributesNum!==O||r.index!==L}function x(H,P,z,L){const G={},q=P.attributes;let O=0;const rt=z.getAttributes();for(const W in rt)if(rt[W].location>=0){let st=q[W];st===void 0&&(W==="instanceMatrix"&&H.instanceMatrix&&(st=H.instanceMatrix),W==="instanceColor"&&H.instanceColor&&(st=H.instanceColor));const Mt={};Mt.attribute=st,st&&st.data&&(Mt.data=st.data),G[W]=Mt,O++}r.attributes=G,r.attributesNum=O,r.index=L}function w(){const H=r.newAttributes;for(let P=0,z=H.length;P<z;P++)H[P]=0}function m(H){c(H,0)}function c(H,P){const z=r.newAttributes,L=r.enabledAttributes,G=r.attributeDivisors;z[H]=1,L[H]===0&&(s.enableVertexAttribArray(H),L[H]=1),G[H]!==P&&(s.vertexAttribDivisor(H,P),G[H]=P)}function M(){const H=r.newAttributes,P=r.enabledAttributes;for(let z=0,L=P.length;z<L;z++)P[z]!==H[z]&&(s.disableVertexAttribArray(z),P[z]=0)}function S(H,P,z,L,G,q,O){O===!0?s.vertexAttribIPointer(H,P,z,G,q):s.vertexAttribPointer(H,P,z,L,G,q)}function E(H,P,z,L){w();const G=L.attributes,q=z.getAttributes(),O=P.defaultAttributeValues;for(const rt in q){const W=q[rt];if(W.location>=0){let X=G[rt];if(X===void 0&&(rt==="instanceMatrix"&&H.instanceMatrix&&(X=H.instanceMatrix),rt==="instanceColor"&&H.instanceColor&&(X=H.instanceColor)),X!==void 0){const st=X.normalized,Mt=X.itemSize,Dt=t.get(X);if(Dt===void 0)continue;const Y=Dt.buffer,xt=Dt.type,Et=Dt.bytesPerElement,it=xt===s.INT||xt===s.UNSIGNED_INT||X.gpuType===N2;if(X.isInterleavedBufferAttribute){const at=X.data,bt=at.isInterleavedBuffer===!0?at.stride:at.itemSize,Zt=X.offset;if(at.isInstancedInterleavedBuffer||at.isInstancedBufferAttribute){for(let kt=0;kt<W.locationSize;kt++)c(W.location+kt,at.meshPerAttribute);H.isInstancedMesh!==!0&&L._maxInstanceCount===void 0&&(L._maxInstanceCount=at.meshPerAttribute*at.count)}else for(let kt=0;kt<W.locationSize;kt++)m(W.location+kt);s.bindBuffer(s.ARRAY_BUFFER,Y);for(let kt=0;kt<W.locationSize;kt++)S(W.location+kt,Mt/W.locationSize,xt,st,bt*Et,(Zt+Mt/W.locationSize*kt)*Et,it)}else{if(X.isInstancedBufferAttribute){for(let at=0;at<W.locationSize;at++)c(W.location+at,X.meshPerAttribute);H.isInstancedMesh!==!0&&L._maxInstanceCount===void 0&&(L._maxInstanceCount=X.meshPerAttribute*X.count)}else for(let at=0;at<W.locationSize;at++)m(W.location+at);s.bindBuffer(s.ARRAY_BUFFER,Y);for(let at=0;at<W.locationSize;at++)S(W.location+at,Mt/W.locationSize,xt,st,Mt*Et,Mt/W.locationSize*at*Et,it)}}else if(O!==void 0){const st=O[rt];if(st!==void 0)switch(st.length){case 2:s.vertexAttrib2fv(W.location,st);break;case 3:s.vertexAttrib3fv(W.location,st);break;case 4:s.vertexAttrib4fv(W.location,st);break;default:s.vertexAttrib1fv(W.location,st)}}}}M()}function A(){I();for(const H in i){const P=i[H];for(const z in P){const L=P[z];for(const G in L){const q=L[G];for(const O in q)p(q[O].object),delete q[O];delete L[G]}}delete i[H]}}function k(H){if(i[H.id]===void 0)return;const P=i[H.id];for(const z in P){const L=P[z];for(const G in L){const q=L[G];for(const O in q)p(q[O].object),delete q[O];delete L[G]}}delete i[H.id]}function Q(H){for(const P in i){const z=i[P];for(const L in z){const G=z[L];if(G[H.id]===void 0)continue;const q=G[H.id];for(const O in q)p(q[O].object),delete q[O];delete G[H.id]}}}function y(H){for(const P in i){const z=i[P],L=H.isInstancedMesh===!0?H.id:0,G=z[L];if(G!==void 0){for(const q in G){const O=G[q];for(const rt in O)p(O[rt].object),delete O[rt];delete G[q]}delete z[L],Object.keys(z).length===0&&delete i[P]}}}function I(){R(),o=!0,r!==a&&(r=a,d(r.object))}function R(){a.geometry=null,a.program=null,a.wireframe=!1}return{setup:l,reset:I,resetDefaultState:R,dispose:A,releaseStatesOfGeometry:k,releaseStatesOfObject:y,releaseStatesOfProgram:Q,initAttributes:w,enableAttribute:m,disableUnusedAttributes:M}}function V0(s,t,e){let i;function a(h){i=h}function r(h,d){s.drawArrays(i,h,d),e.update(d,i,1)}function o(h,d,p){p!==0&&(s.drawArraysInstanced(i,h,d,p),e.update(d,i,p))}function l(h,d,p){if(p===0)return;t.get("WEBGL_multi_draw").multiDrawArraysWEBGL(i,h,0,d,0,p);let u=0;for(let f=0;f<p;f++)u+=d[f];e.update(u,i,1)}this.setMode=a,this.render=r,this.renderInstances=o,this.renderMultiDraw=l}function U0(s,t,e,i){let a;function r(){if(a!==void 0)return a;if(t.has("EXT_texture_filter_anisotropic")===!0){const Q=t.get("EXT_texture_filter_anisotropic");a=s.getParameter(Q.MAX_TEXTURE_MAX_ANISOTROPY_EXT)}else a=0;return a}function o(Q){return!(Q!==gn&&i.convert(Q)!==s.getParameter(s.IMPLEMENTATION_COLOR_READ_FORMAT))}function l(Q){const y=Q===wn&&(t.has("EXT_color_buffer_half_float")||t.has("EXT_color_buffer_float"));return!(Q!==qe&&Q!==Qn&&!y&&i.convert(Q)!==s.getParameter(s.IMPLEMENTATION_COLOR_READ_TYPE))}function h(Q){if(Q==="highp"){if(s.getShaderPrecisionFormat(s.VERTEX_SHADER,s.HIGH_FLOAT).precision>0&&s.getShaderPrecisionFormat(s.FRAGMENT_SHADER,s.HIGH_FLOAT).precision>0)return"highp";Q="mediump"}return Q==="mediump"&&s.getShaderPrecisionFormat(s.VERTEX_SHADER,s.MEDIUM_FLOAT).precision>0&&s.getShaderPrecisionFormat(s.FRAGMENT_SHADER,s.MEDIUM_FLOAT).precision>0?"mediump":"lowp"}let d=e.precision!==void 0?e.precision:"highp";const p=h(d);p!==d&&(Ut("WebGLRenderer:",d,"not supported, using",p,"instead."),d=p);const T=e.reversedDepthBuffer===!0&&t.has("EXT_clip_control"),u=e.logarithmicDepthBuffer===!0&&T===!1;e.reversedDepthBuffer===!0&&T===!1&&Ut("WebGLRenderer: Unable to use reversed depth buffer due to missing EXT_clip_control extension. Fallback to default depth buffer."),e.logarithmicDepthBuffer===!0&&T===!0&&Ut("WebGLRenderer: Logarithmic depth buffer is ignored when reversed depth buffer is enabled.");const f=s.getParameter(s.MAX_TEXTURE_IMAGE_UNITS),x=s.getParameter(s.MAX_VERTEX_TEXTURE_IMAGE_UNITS),w=s.getParameter(s.MAX_TEXTURE_SIZE),m=s.getParameter(s.MAX_CUBE_MAP_TEXTURE_SIZE),c=s.getParameter(s.MAX_VERTEX_ATTRIBS),M=s.getParameter(s.MAX_VERTEX_UNIFORM_VECTORS),S=s.getParameter(s.MAX_VARYING_VECTORS),E=s.getParameter(s.MAX_FRAGMENT_UNIFORM_VECTORS),A=s.getParameter(s.MAX_SAMPLES),k=s.getParameter(s.SAMPLES);return{isWebGL2:!0,getMaxAnisotropy:r,getMaxPrecision:h,textureFormatReadable:o,textureTypeReadable:l,precision:d,logarithmicDepthBuffer:u,reversedDepthBuffer:T,maxTextures:f,maxVertexTextures:x,maxTextureSize:w,maxCubemapSize:m,maxAttributes:c,maxVertexUniforms:M,maxVaryings:S,maxFragmentUniforms:E,maxSamples:A,samples:k}}function B0(s){const t=this;let e=null,i=0,a=!1,r=!1;const o=new zn,l=new Ot,h={value:null,needsUpdate:!1};this.uniform=h,this.numPlanes=0,this.numIntersection=0,this.init=function(T,u){const f=T.length!==0||u||i!==0||a;return a=u,i=T.length,f},this.beginShadows=function(){r=!0,p(null)},this.endShadows=function(){r=!1},this.setGlobalState=function(T,u){e=p(T,u,0)},this.setState=function(T,u,f){const x=T.clippingPlanes,w=T.clipIntersection,m=T.clipShadows,c=s.get(T);if(!a||x===null||x.length===0||r&&!m)r?p(null):d();else{const M=r?0:i,S=M*4;let E=c.clippingState||null;h.value=E,E=p(x,u,S,f);for(let A=0;A!==S;++A)E[A]=e[A];c.clippingState=E,this.numIntersection=w?this.numPlanes:0,this.numPlanes+=M}};function d(){h.value!==e&&(h.value=e,h.needsUpdate=i>0),t.numPlanes=i,t.numIntersection=0}function p(T,u,f,x){const w=T!==null?T.length:0;let m=null;if(w!==0){if(m=h.value,x!==!0||m===null){const c=f+w*4,M=u.matrixWorldInverse;l.getNormalMatrix(M),(m===null||m.length<c)&&(m=new Float32Array(c));for(let S=0,E=f;S!==w;++S,E+=4)o.copy(T[S]).applyMatrix4(M,l),o.normal.toArray(m,E),m[E+3]=o.constant}h.value=m,h.needsUpdate=!0}return t.numPlanes=w,t.numIntersection=0,m}}class X2 extends xn{constructor(t=1,e={}){super(t,t,e),this.isWebGLCubeRenderTarget=!0;const i={width:t,height:t,depth:1},a=[i,i,i,i,i,i];this.texture=new qr(a),this._setTextureOptions(e),this.texture.isRenderTargetTexture=!0}fromEquirectangularTexture(t,e){this.texture.type=e.type,this.texture.colorSpace=e.colorSpace,this.texture.generateMipmaps=e.generateMipmaps,this.texture.minFilter=e.minFilter,this.texture.magFilter=e.magFilter;const i={uniforms:{tEquirect:{value:null}},vertexShader:`

				varying vec3 vWorldDirection;

				vec3 transformDirection( in vec3 dir, in mat4 matrix ) {

					return normalize( ( matrix * vec4( dir, 0.0 ) ).xyz );

				}

				void main() {

					vWorldDirection = transformDirection( position, modelMatrix );

					#include <begin_vertex>
					#include <project_vertex>

				}
			`,fragmentShader:`

				uniform sampler2D tEquirect;

				varying vec3 vWorldDirection;

				#include <common>

				void main() {

					vec3 direction = normalize( vWorldDirection );

					vec2 sampleUV = equirectUv( direction );

					gl_FragColor = texture2D( tEquirect, sampleUV );

				}
			`},a=new as(5,5,5),r=new li({name:"CubemapFromEquirect",uniforms:Ii(i.uniforms),vertexShader:i.vertexShader,fragmentShader:i.fragmentShader,side:Ge,blending:Li});r.uniforms.tEquirect.value=e;const o=new dn(a,r),l=e.minFilter;return e.minFilter===Xn&&(e.minFilter=ze),new F2(1,10,this).update(t,o),e.minFilter=l,o.geometry.dispose(),o.material.dispose(),this}clear(t,e=!0,i=!0,a=!0){const r=t.getRenderTarget();for(let o=0;o<6;o++)t.setRenderTarget(this,o),t.clear(e,i,a);t.setRenderTarget(r)}}const G1=256,O0=3,z0=20,i3=256,s3=16,G0=3,Z0=new N,W0=new $t;class na{constructor(t){this._renderer=t,this._cubeSize=0,this._sourceTarget=null,this._cubeCamera=new F2(1,10,null),this._boxMesh=new dn(new as(5,5,5),null),this._cubemapMaterial=null,this._equirectMaterial=null,this._blurMaterial=null,this._ggxMaterial=null,this._integrationMaterial=null}fromScene(t,e=0,i=.1,a=100,r={}){const{size:o=256,position:l=Z0}=r,h=this._renderer;this._setSize(o);const d=this._allocateTarget(),p=this._getSourceTarget(!0);e>0&&(p.texture.mipmapsAutoUpdate=!1);const T=h.autoClear,u=h.autoClearColor,f=h.autoClearDepth,x=h.autoClearStencil,w=t.background;h.autoClear=!0,h.autoClearColor=!0,h.autoClearDepth=!0,h.autoClearStencil=!0,w===null&&(t.background=h.getClearColor(W0));const m=new F2(i,a,p);return m.position.copy(l),m.update(h,t),h.autoClear=T,h.autoClearColor=u,h.autoClearDepth=f,h.autoClearStencil=x,t.background=w,e>0&&(p.texture.mipmapsAutoUpdate=!0,this._blur(d,e)),this._applyPMREM(d),d}fromEquirectangular(t,e=null){return this._fromTexture(t,e)}fromCubemap(t,e=null){return this._fromTexture(t,e)}compileCubemapShader(){this._cubemapMaterial===null&&(this._cubemapMaterial=X1(),this._compileMaterial(this._cubemapMaterial))}compileEquirectangularShader(){this._equirectMaterial===null&&(this._equirectMaterial=W1(),this._compileMaterial(this._equirectMaterial))}dispose(){this._sourceTarget!==null&&this._sourceTarget.dispose(),this._cubemapMaterial!==null&&this._cubemapMaterial.dispose(),this._equirectMaterial!==null&&this._equirectMaterial.dispose(),this._blurMaterial!==null&&this._blurMaterial.dispose(),this._ggxMaterial!==null&&this._ggxMaterial.dispose(),this._integrationMaterial!==null&&this._integrationMaterial.dispose(),this._boxMesh.geometry.dispose()}static lodToRoughness(t,e){return e>0?1-Math.sqrt(1-t/e):0}_setSize(t){this._cubeSize=Math.max(G1,To(t))}_fromTexture(t,e){t.mapping===Hi||t.mapping===ts?this._setSize(t.image.length===0?G1:t.image[0].width||t.image[0].image.width):this._setSize(t.image.width/4);const i=e||this._allocateTarget();return this._textureToCubemap(t),this._applyPMREM(i),i}_allocateTarget(){const t=this._cubeSize,e=Z1(t,!1,!1),i=Math.log2(t)-O0;for(let a=0;a<=i;a++)e.texture.mipmaps.push({width:t>>a,height:t>>a});return e.texture.name="PMREM",e.texture.isPMREMTexture=!0,e}_getSourceTarget(t=!1){const e=this._cubeSize,i=this._sourceTarget;return(i===null||i.width!==e||t&&i.depthBuffer===!1)&&(i!==null&&i.dispose(),this._sourceTarget=Z1(e,!0,t)),this._sourceTarget}_compileMaterial(t){this._boxMesh.material=t,this._renderer.compile(this._boxMesh,this._cubeCamera.children[0])}_renderCube(t,e,i){const a=this._boxMesh,r=this._cubeCamera;a.material=i,r.renderTarget=t,r.activeMipmapLevel=e;const o=t.width>>e;t.viewport.set(0,0,o,o),r.update(this._renderer,a),t.viewport.set(0,0,t.width,t.height)}_textureToCubemap(t){let e;t.mapping===Hi||t.mapping===ts?(this._cubemapMaterial===null&&(this._cubemapMaterial=X1()),e=this._cubemapMaterial,e.uniforms.flipEnvMap.value=t.isRenderTargetTexture===!1?-1:1):(this._equirectMaterial===null&&(this._equirectMaterial=W1()),e=this._equirectMaterial),e.uniforms.envMap.value=t,this._renderCube(this._getSourceTarget(),0,e)}_applyPMREM(t){this._ggxMaterial===null&&(this._ggxMaterial=X0(),this._integrationMaterial=q0());const e=this._cubeSize,i=t.texture.mipmaps.length-1,a=this._ggxMaterial.uniforms;a.envMap.value=this._sourceTarget.texture;const r=this._integrationMaterial.uniforms;r.envMap.value=this._sourceTarget.texture,r.sourceLod.value=Math.log2(e/s3);for(let o=0;o<=i;o++){const l=na.lodToRoughness(o,i);if(o>i-G0)r.roughness.value=l,this._renderCube(t,o,this._integrationMaterial);else{const h=l>0?Math.log2(e)+.5*Math.log2(6/(i3*Math.pow(l,4)))+.5:0;a.roughness.value=l,a.lodBias.value=h,this._renderCube(t,o,this._ggxMaterial)}}}_blur(t,e){this._blurMaterial===null&&(this._blurMaterial=j0());const i=this._blurMaterial,a=i.uniforms,r=this._sourceTarget;a.sigma.value=Math.min(e,Math.PI)/Math.SQRT2,a.envMap.value=r.texture,this._renderCube(t,0,i),a.envMap.value=t.texture,this._renderCube(r,0,i)}}function Z1(s,t,e){return new X2(s,{minFilter:Xn,generateMipmaps:t,type:wn,colorSpace:qs,depthBuffer:e})}function rs(s,t,e){return new li({name:s,uniforms:t,vertexShader:jt.cube_vert,fragmentShader:e,side:Ge,blending:Li,depthTest:!1,depthWrite:!1})}function X0(){return rs("PMREMGGXConvolution",{envMap:{value:null},roughness:{value:0},lodBias:{value:0}},`

		#define GGX_SAMPLES ${i3}u

		varying vec3 vWorldDirection;

		uniform samplerCube envMap;
		uniform float roughness;
		uniform float lodBias;

		#include <common>

		// Van der Corput radical inverse
		float radicalInverse_VdC( uint bits ) {

			bits = ( bits << 16u ) | ( bits >> 16u );
			bits = ( ( bits & 0x55555555u ) << 1u ) | ( ( bits & 0xAAAAAAAAu ) >> 1u );
			bits = ( ( bits & 0x33333333u ) << 2u ) | ( ( bits & 0xCCCCCCCCu ) >> 2u );
			bits = ( ( bits & 0x0F0F0F0Fu ) << 4u ) | ( ( bits & 0xF0F0F0F0u ) >> 4u );
			bits = ( ( bits & 0x00FF00FFu ) << 8u ) | ( ( bits & 0xFF00FF00u ) >> 8u );
			return float( bits ) * 2.3283064365386963e-10; // / 0x100000000

		}

		// Hammersley sequence
		vec2 hammersley( uint i, uint N ) {

			return vec2( float( i ) / float( N ), radicalInverse_VdC( i ) );

		}

		void main() {

			vec3 N = normalize( vWorldDirection );

			// For very low roughness, just sample the environment directly
			if ( roughness < 0.001 ) {

				gl_FragColor = vec4( textureLod( envMap, N, 0.0 ).rgb, 1.0 );
				return;

			}

			float alpha = roughness * roughness;
			float alpha2 = alpha * alpha;

			// Tangent space basis for VNDF sampling
			vec3 up = abs( N.z ) < 0.999 ? vec3( 0.0, 0.0, 1.0 ) : vec3( 1.0, 0.0, 0.0 );
			vec3 tangent = normalize( cross( up, N ) );
			vec3 bitangent = cross( N, tangent );

			vec3 prefilteredColor = vec3( 0.0 );
			float totalWeight = 0.0;

			for ( uint i = 0u; i < GGX_SAMPLES; i ++ ) {

				vec2 Xi = hammersley( i, GGX_SAMPLES );

				// With V = N, sample the reflected direction directly.
				float invQ = 1.0 / ( 1.0 - Xi.x + alpha2 * Xi.x );
				float NdotL = ( 1.0 - Xi.x - alpha2 * Xi.x ) * invQ;

				if ( NdotL > 0.0 ) {

					float phi = 2.0 * PI * Xi.y;
					float sinTheta = 2.0 * alpha * sqrt( Xi.x * ( 1.0 - Xi.x ) ) * invQ;
					vec3 L = N * NdotL + ( tangent * cos( phi ) + bitangent * sin( phi ) ) * sinTheta;

					// Match the source mip to the sample's solid angle. The terms
					// independent of the sample are precomputed in lodBias.
					float d = alpha2 * invQ;
					float lod = max( log2( d ) + lodBias, 0.0 );

					// Weight by NdotL for the split-sum approximation
					prefilteredColor += textureLod( envMap, L, lod ).rgb * NdotL;
					totalWeight += NdotL;

				}

			}

			gl_FragColor = vec4( prefilteredColor / totalWeight, 1.0 );

		}
	`)}function q0(){return rs("PMREMGGXIntegration",{envMap:{value:null},roughness:{value:0},sourceLod:{value:0},sourceSize:{value:s3}},`

		varying vec3 vWorldDirection;

		uniform samplerCube envMap;
		uniform float roughness;
		uniform float sourceLod;
		uniform int sourceSize;

		void main() {

			vec3 N = normalize( vWorldDirection );

			float alpha = roughness * roughness;
			float alpha2 = alpha * alpha;

			float texelSize = 2.0 / float( sourceSize );

			vec3 prefilteredColor = vec3( 0.0 );
			float totalWeight = 0.0;

			// Pair opposite texels: only the one in N's hemisphere contributes.
			for ( int face = 0; face < 3; face ++ ) {

				for ( int y = 0; y < sourceSize; y ++ ) {

					for ( int x = 0; x < sourceSize; x ++ ) {

						vec2 uv = ( vec2( x, y ) + 0.5 ) * texelSize - 1.0;
						vec3 texelDirection = face == 0 ? vec3( 1.0, uv ) : ( face == 1 ? vec3( uv.x, 1.0, uv.y ) : vec3( uv, 1.0 ) );

						float invDistance = inversesqrt( 1.0 + dot( uv, uv ) );
						float NdotL = dot( N, texelDirection );
						texelDirection *= NdotL < 0.0 ? - 1.0 : 1.0;
						NdotL = abs( NdotL ) * invDistance;

						// With V = N, NdotH squared is ( 1 + NdotL ) / 2. Common factors
						// in the GGX distribution and texel solid angle cancel when normalized.
						float d = 1.0 + alpha2 + ( alpha2 - 1.0 ) * NdotL;
						float weight = NdotL * invDistance * invDistance * invDistance / ( d * d );

						prefilteredColor += textureLod( envMap, texelDirection, sourceLod ).rgb * weight;
						totalWeight += weight;

					}

				}

			}

			gl_FragColor = vec4( prefilteredColor / totalWeight, 1.0 );

		}
	`)}function j0(){return rs("PMREMSphericalGaussianBlur",{envMap:{value:null},sigma:{value:0}},`

		#define SAMPLES ${z0}
		#define GOLDEN_ANGLE 2.39996322973

		varying vec3 vWorldDirection;

		uniform samplerCube envMap;
		uniform float sigma;

		#include <common>

		void main() {

			vec3 outputDirection = normalize( vWorldDirection );

			vec3 up = abs( outputDirection.z ) < 0.999 ? vec3( 0.0, 0.0, 1.0 ) : vec3( 1.0, 0.0, 0.0 );
			vec3 tangent = normalize( cross( up, outputDirection ) );
			vec3 bitangent = cross( outputDirection, tangent );

			// Truncate the kernel at three standard deviations or at the antipode.
			float thetaMax = min( 3.0 * sigma, PI );
			float truncation = 1.0 - exp( - 0.5 * thetaMax * thetaMax / ( sigma * sigma ) );

			vec3 accumColor = vec3( 0.0 );
			float accumWeight = 0.0;

			for ( int i = 0; i < SAMPLES; i ++ ) {

				// Stratified inverse-CDF sampling of the Gaussian, placed on a golden-angle spiral.
				float stratum = ( float( i ) + 0.5 ) / float( SAMPLES );
				float theta = sigma * sqrt( - 2.0 * log( 1.0 - stratum * truncation ) );
				float phi = float( i ) * GOLDEN_ANGLE;

				vec3 offset = cos( phi ) * tangent + sin( phi ) * bitangent;
				vec3 sampleDirection = cos( theta ) * outputDirection + sin( theta ) * offset;

				// Correct the planar sample density to solid angle.
				float weight = sin( theta ) / theta;

				accumColor += weight * textureLod( envMap, sampleDirection, 0.0 ).rgb;
				accumWeight += weight;

			}

			gl_FragColor = vec4( accumColor / accumWeight, 1.0 );

		}
	`)}function W1(){return rs("PMREMEquirectangularToCubemap",{envMap:{value:null}},`

		varying vec3 vWorldDirection;

		uniform sampler2D envMap;

		#include <common>

		void main() {

			// Average four subpixel samples to preserve small, bright features.
			vec3 direction = normalize( vWorldDirection );
			vec3 dx = dFdx( direction ) * 0.25;
			vec3 dy = dFdy( direction ) * 0.25;

			vec3 color = textureLod( envMap, equirectUv( normalize( direction - dx - dy ) ), 0.0 ).rgb;
			color += textureLod( envMap, equirectUv( normalize( direction + dx - dy ) ), 0.0 ).rgb;
			color += textureLod( envMap, equirectUv( normalize( direction - dx + dy ) ), 0.0 ).rgb;
			color += textureLod( envMap, equirectUv( normalize( direction + dx + dy ) ), 0.0 ).rgb;
			gl_FragColor = vec4( color * 0.25, 1.0 );

		}
	`)}function X1(){return rs("PMREMCubemapToCubemap",{envMap:{value:null},flipEnvMap:{value:-1}},`

		varying vec3 vWorldDirection;

		uniform samplerCube envMap;
		uniform float flipEnvMap;

		void main() {

			gl_FragColor = vec4( textureCube( envMap, vec3( flipEnvMap * vWorldDirection.x, vWorldDirection.yz ) ).rgb, 1.0 );

		}
	`)}function Y0(s){let t=new WeakMap,e=new WeakMap,i=null;function a(u,f=!1){return u==null?null:f?o(u):r(u)}function r(u){if(u&&u.isTexture){const f=u.mapping;if(f===fa||f===Ta)if(t.has(u)){const x=t.get(u).texture;return l(x,u.mapping)}else{const x=u.image;if(x&&x.height>0){const w=new X2(x.height);return w.fromEquirectangularTexture(s,u),t.set(u,w),u.addEventListener("dispose",d),l(w.texture,u.mapping)}else return null}}return u}function o(u){if(u&&u.isTexture&&u.isPMREMTexture!==!0){const f=u.mapping,x=f===fa||f===Ta,w=f===Hi||f===ts;if(x||w){let m=e.get(u);const c=m!==void 0?m.texture.pmremVersion:0;if(u.isRenderTargetTexture&&u.pmremVersion!==c)return i===null&&(i=new na(s)),m=x?i.fromEquirectangular(u,m):i.fromCubemap(u,m),m.texture.pmremVersion=u.pmremVersion,e.set(u,m),m.texture;if(m!==void 0)return m.texture;{const M=u.image;return x&&M&&M.height>0||w&&M&&h(M)?(i===null&&(i=new na(s)),m=x?i.fromEquirectangular(u):i.fromCubemap(u),m.texture.pmremVersion=u.pmremVersion,e.set(u,m),u.addEventListener("dispose",p),m.texture):null}}}return u}function l(u,f){return f===fa?u.mapping=Hi:f===Ta&&(u.mapping=ts),u}function h(u){let f=0;const x=6;for(let w=0;w<x;w++)u[w]!==void 0&&f++;return f===x}function d(u){const f=u.target;f.removeEventListener("dispose",d);const x=t.get(f);x!==void 0&&(t.delete(f),x.dispose())}function p(u){const f=u.target;f.removeEventListener("dispose",p);const x=e.get(f);x!==void 0&&(e.delete(f),x.dispose())}function T(){t=new WeakMap,e=new WeakMap,i!==null&&(i.dispose(),i=null)}return{get:a,dispose:T}}function J0(s){const t={};function e(i){if(t[i]!==void 0)return t[i];const a=s.getExtension(i);return t[i]=a,a}return{has:function(i){return e(i)!==null},init:function(){e("EXT_color_buffer_float"),e("WEBGL_clip_cull_distance"),e("OES_texture_float_linear"),e("EXT_color_buffer_half_float"),e("WEBGL_multisampled_render_to_texture"),e("WEBGL_render_shared_exponent")},get:function(i){const a=e(i);return a===null&&zs("WebGLRenderer: "+i+" extension not supported."),a}}}function K0(s,t,e,i){const a={},r=new WeakMap,o=new FinalizationRegistry(x=>delete a[x]);function l(x){h(x.target)}function h(x){x.index!==null&&t.remove(x.index);for(const m in x.attributes)t.remove(x.attributes[m]);x.removeEventListener("dispose",l),delete a[x.id],o.unregister(x);const w=r.get(x);w&&(t.remove(w),r.delete(x)),i.releaseStatesOfGeometry(x),x.isInstancedBufferGeometry===!0&&delete x._maxInstanceCount,e.memory.geometries--}function d(x,w){return a[w.id]!==void 0||(w.addEventListener("dispose",l),a[w.id]=new WeakRef(w),o.register(w,w.id,w),e.memory.geometries++),w}function p(x){const w=x.attributes;for(const m in w)t.update(w[m],s.ARRAY_BUFFER)}function T(x){const w=x.index,m=x.attributes.position;let c=0;if(m===void 0)return;const M=w!==null?w.array.length:m.array.length/3-1,S=m.count>=65535?zr:Or,E=new S(Math.ceil(M/3)*6,1),A=E.array;if(w!==null){const Q=w.array;c=w.version;for(let y=0,I=0;y<M;y+=3){const R=Q[y+0],H=Q[y+1],P=Q[y+2];A[I++]=R,A[I++]=H,A[I++]=H,A[I++]=P,A[I++]=P,A[I++]=R}}else{c=m.version;for(let Q=0,y=0;Q<M;Q+=3){const I=Q+0,R=Q+1,H=Q+2;A[y++]=I,A[y++]=R,A[y++]=R,A[y++]=H,A[y++]=H,A[y++]=I}}E.version=c;const k=r.get(x);k&&t.remove(k),r.set(x,E)}function u(x){const w=r.get(x);if(w){const m=x.index;m!==null&&w.version<m.version&&T(x)}else T(x);return r.get(x)}function f(){for(const x in a){const w=a[x].deref();w!==void 0&&h(w)}}return{get:d,update:p,getWireframeAttribute:u,dispose:f}}function $0(s,t,e){let i;function a(T){i=T}let r,o;function l(T){r=T.type,o=T.bytesPerElement}function h(T,u){s.drawElements(i,u,r,T*o),e.update(u,i,1)}function d(T,u,f){f!==0&&(s.drawElementsInstanced(i,u,r,T*o,f),e.update(u,i,f))}function p(T,u,f){if(f===0)return;t.get("WEBGL_multi_draw").multiDrawElementsWEBGL(i,u,0,r,T,0,f);let w=0;for(let m=0;m<f;m++)w+=u[m];e.update(w,i,1)}this.setMode=a,this.setIndex=l,this.render=h,this.renderInstances=d,this.renderMultiDraw=p}function t6(s){const t={geometries:0,textures:0},e={frame:0,calls:0,triangles:0,points:0,lines:0};function i(r,o,l){switch(e.calls++,o){case s.TRIANGLES:e.triangles+=l*(r/3);break;case s.LINES:e.lines+=l*(r/2);break;case s.LINE_STRIP:e.lines+=l*(r-1);break;case s.LINE_LOOP:e.lines+=l*r;break;case s.POINTS:e.points+=l*r;break;default:ae("WebGLInfo: Unknown draw mode:",o);break}}function a(){e.calls=0,e.triangles=0,e.points=0,e.lines=0}return{memory:t,render:e,programs:null,autoReset:!0,reset:a,update:i}}function e6(s,t,e){const i=new WeakMap,a=new Qe;function r(o,l,h){const d=o.morphTargetInfluences,p=l.morphAttributes.position||l.morphAttributes.normal||l.morphAttributes.color,T=p!==void 0?p.length:0;let u=i.get(l);if(u===void 0||u.count!==T){let I=function(){Q.dispose(),i.delete(l),l.removeEventListener("dispose",I)};u!==void 0&&u.texture.dispose();const f=l.morphAttributes.position!==void 0,x=l.morphAttributes.normal!==void 0,w=l.morphAttributes.color!==void 0,m=l.morphAttributes.position||[],c=l.morphAttributes.normal||[],M=l.morphAttributes.color||[];let S=0;f===!0&&(S=1),x===!0&&(S=2),w===!0&&(S=3);let E=l.attributes.position.count*S,A=1;E>t.maxTextureSize&&(A=Math.ceil(E/t.maxTextureSize),E=t.maxTextureSize);const k=new Float32Array(E*A*4*T),Q=new Vr(k,E,A,T);Q.type=Qn,Q.needsUpdate=!0;const y=S*4;for(let R=0;R<T;R++){const H=m[R],P=c[R],z=M[R],L=E*A*4*R;for(let G=0;G<H.count;G++){const q=G*y;f===!0&&(a.fromBufferAttribute(H,G),k[L+q+0]=a.x,k[L+q+1]=a.y,k[L+q+2]=a.z,k[L+q+3]=0),x===!0&&(a.fromBufferAttribute(P,G),k[L+q+4]=a.x,k[L+q+5]=a.y,k[L+q+6]=a.z,k[L+q+7]=0),w===!0&&(a.fromBufferAttribute(z,G),k[L+q+8]=a.x,k[L+q+9]=a.y,k[L+q+10]=a.z,k[L+q+11]=z.itemSize===4?a.w:1)}}u={count:T,texture:Q,size:new Wt(E,A)},i.set(l,u),l.addEventListener("dispose",I)}if(o.isInstancedMesh===!0&&o.morphTexture!==null)h.getUniforms().setValue(s,"morphTexture",o.morphTexture,e);else{let f=0;for(let w=0;w<d.length;w++)f+=d[w];const x=l.morphTargetsRelative?1:1-f;h.getUniforms().setValue(s,"morphTargetBaseInfluence",x),h.getUniforms().setValue(s,"morphTargetInfluences",d)}h.getUniforms().setValue(s,"morphTargetsTexture",u.texture,e),h.getUniforms().setValue(s,"morphTargetsTextureSize",u.size)}return{update:r}}function n6(s,t,e,i,a){let r=new WeakMap;function o(d){const p=a.render.frame,T=d.geometry,u=t.get(d,T);if(r.get(u)!==p&&(t.update(u),r.set(u,p)),d.isInstancedMesh&&(d.hasEventListener("dispose",h)===!1&&d.addEventListener("dispose",h),r.get(d)!==p&&(e.update(d.instanceMatrix,s.ARRAY_BUFFER),d.instanceColor!==null&&e.update(d.instanceColor,s.ARRAY_BUFFER),r.set(d,p))),d.isSkinnedMesh){const f=d.skeleton;r.get(f)!==p&&(f.update(),r.set(f,p))}return u}function l(){r=new WeakMap}function h(d){const p=d.target;p.removeEventListener("dispose",h),i.releaseStatesOfObject(p),e.remove(p.instanceMatrix),p.instanceColor!==null&&e.remove(p.instanceColor)}return{update:o,dispose:l}}const i6={[Qr]:"LINEAR_TONE_MAPPING",[gr]:"REINHARD_TONE_MAPPING",[xr]:"CINEON_TONE_MAPPING",[_r]:"ACES_FILMIC_TONE_MAPPING",[wr]:"AGX_TONE_MAPPING",[yr]:"NEUTRAL_TONE_MAPPING",[vr]:"CUSTOM_TONE_MAPPING"};function s6(s,t,e,i,a,r){const o=new xn(t,e,{type:s,depthBuffer:a,stencilBuffer:r,samples:i?4:0,storeMultisampledDepthBuffer:!1,storeMultisampledStencilBuffer:!1,resolveDepthBuffer:!1,resolveStencilBuffer:!1});let l=null,h=null,d=null;const p=new Ze;p.setAttribute("position",new Ne([-1,3,0,-1,-1,0,3,-1,0],3)),p.setAttribute("uv",new Ne([0,2,0,0,2,0],2));const T=new Xo({uniforms:{tDiffuse:{value:null}},vertexShader:`
			precision highp float;

			uniform mat4 modelViewMatrix;
			uniform mat4 projectionMatrix;

			attribute vec3 position;
			attribute vec2 uv;

			varying vec2 vUv;

			void main() {
				vUv = uv;
				gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
			}`,fragmentShader:`
			precision highp float;

			uniform sampler2D tDiffuse;

			varying vec2 vUv;

			#include <tonemapping_pars_fragment>
			#include <colorspace_pars_fragment>

			void main() {
				gl_FragColor = texture2D( tDiffuse, vUv );

				#ifdef LINEAR_TONE_MAPPING
					gl_FragColor.rgb = LinearToneMapping( gl_FragColor.rgb );
				#elif defined( REINHARD_TONE_MAPPING )
					gl_FragColor.rgb = ReinhardToneMapping( gl_FragColor.rgb );
				#elif defined( CINEON_TONE_MAPPING )
					gl_FragColor.rgb = CineonToneMapping( gl_FragColor.rgb );
				#elif defined( ACES_FILMIC_TONE_MAPPING )
					gl_FragColor.rgb = ACESFilmicToneMapping( gl_FragColor.rgb );
				#elif defined( AGX_TONE_MAPPING )
					gl_FragColor.rgb = AgXToneMapping( gl_FragColor.rgb );
				#elif defined( NEUTRAL_TONE_MAPPING )
					gl_FragColor.rgb = NeutralToneMapping( gl_FragColor.rgb );
				#elif defined( CUSTOM_TONE_MAPPING )
					gl_FragColor.rgb = CustomToneMapping( gl_FragColor.rgb );
				#endif

				#ifdef SRGB_TRANSFER
					gl_FragColor = sRGBTransferOETF( gl_FragColor );
				#endif
			}`,depthTest:!1,depthWrite:!1}),u=new dn(p,T),f=new t3(-1,1,1,-1,0,1);let x=null,w=null,m=!1,c,M=null,S=[],E=!1;this.setSize=function(A,k){o.setSize(A,k),l!==null&&l.setSize(A,k),h!==null&&h.setSize(A,k);for(let Q=0;Q<S.length;Q++){const y=S[Q];y.setSize&&y.setSize(A,k)}},this.setEffects=function(A){S=A,E=S.length>0&&S[0].isRenderPass===!0;const k=o.width,Q=o.height;S.length>0&&l===null&&(l=new xn(k,Q,{type:wn,depthBuffer:!1,stencilBuffer:!1}),h=new xn(k,Q,{type:wn,depthBuffer:!1,stencilBuffer:!1}));const y=a===!0&&S.some(I=>I.needsDepthTexture===!0);y!==(o.depthTexture!==null)&&(y===!0&&d===null&&(d=new Pi(k,Q),r===!0&&(d.format=qn,d.type=Fi)),o.dispose(),o.depthTexture=y?d:null,o.resolveDepthBuffer=y,o.storeMultisampledDepthBuffer=y);for(let I=0;I<S.length;I++){const R=S[I];R.setSize&&R.setSize(k,Q),y&&R.needsDepthTexture===!0&&R.setDepthTexture&&R.setDepthTexture(d)}},this.begin=function(A,k){if(m||A.toneMapping===Ln&&S.length===0)return!1;if(M=k,k!==null){const Q=k.width,y=k.height;(o.width!==Q||o.height!==y)&&this.setSize(Q,y)}return E===!1&&A.setRenderTarget(o),c=A.toneMapping,A.toneMapping=Ln,!0},this.hasRenderPass=function(){return E},this.end=function(A,k){A.toneMapping=c,m=!0;let Q=o,y=l;for(let I=0;I<S.length;I++){const R=S[I];R.enabled!==!1&&(R.render(A,y,Q,k),R.needsSwap!==!1&&(Q=y,y=y===l?h:l))}if(x!==A.outputColorSpace||w!==A.toneMapping){x=A.outputColorSpace,w=A.toneMapping,T.defines={},ee.getTransfer(x)===le&&(T.defines.SRGB_TRANSFER="");const I=i6[w];I&&(T.defines[I]=""),T.needsUpdate=!0}T.uniforms.tDiffuse.value=Q.texture,A.setRenderTarget(M),A.render(u,f),M=null,m=!1},this.isCompositing=function(){return m},this.dispose=function(){o.dispose(),l!==null&&l.dispose(),h!==null&&h.dispose(),p.dispose(),T.dispose()}}const a3=new Ie,r3=new Pi(1,1),o3=new jr(1),l3=new Vr,d3=new wo,h3=new qr,q1=[],j1=[],Y1=new Float32Array(16),J1=new Float32Array(9),K1=new Float32Array(4);function Ni(s,t,e){const i=s[0];if(i<=0||i>0)return s;const a=t*e;let r=q1[a];if(r===void 0&&(r=new Float32Array(a),q1[a]=r),t!==0){i.toArray(r,0);for(let o=1,l=0;o!==t;++o)l+=e,s[o].toArray(r,l)}return r}function ye(s,t){if(s.length!==t.length)return!1;for(let e=0,i=s.length;e<i;e++)if(s[e]!==t[e])return!1;return!0}function Me(s,t){for(let e=0,i=t.length;e<i;e++)s[e]=t[e]}function la(s,t){let e=j1[t];e===void 0&&(e=new Int32Array(t),j1[t]=e);for(let i=0;i!==t;++i)e[i]=s.allocateTextureUnit();return e}function a6(s,t){const e=this.cache;e[0]!==t&&(s.uniform1f(this.addr,t),e[0]=t)}function r6(s,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y)&&(s.uniform2f(this.addr,t.x,t.y),e[0]=t.x,e[1]=t.y);else{if(ye(e,t))return;s.uniform2fv(this.addr,t),Me(e,t)}}function o6(s,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z)&&(s.uniform3f(this.addr,t.x,t.y,t.z),e[0]=t.x,e[1]=t.y,e[2]=t.z);else if(t.r!==void 0)(e[0]!==t.r||e[1]!==t.g||e[2]!==t.b)&&(s.uniform3f(this.addr,t.r,t.g,t.b),e[0]=t.r,e[1]=t.g,e[2]=t.b);else{if(ye(e,t))return;s.uniform3fv(this.addr,t),Me(e,t)}}function l6(s,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z||e[3]!==t.w)&&(s.uniform4f(this.addr,t.x,t.y,t.z,t.w),e[0]=t.x,e[1]=t.y,e[2]=t.z,e[3]=t.w);else{if(ye(e,t))return;s.uniform4fv(this.addr,t),Me(e,t)}}function d6(s,t){const e=this.cache,i=t.elements;if(i===void 0){if(ye(e,t))return;s.uniformMatrix2fv(this.addr,!1,t),Me(e,t)}else{if(ye(e,i))return;K1.set(i),s.uniformMatrix2fv(this.addr,!1,K1),Me(e,i)}}function h6(s,t){const e=this.cache,i=t.elements;if(i===void 0){if(ye(e,t))return;s.uniformMatrix3fv(this.addr,!1,t),Me(e,t)}else{if(ye(e,i))return;J1.set(i),s.uniformMatrix3fv(this.addr,!1,J1),Me(e,i)}}function c6(s,t){const e=this.cache,i=t.elements;if(i===void 0){if(ye(e,t))return;s.uniformMatrix4fv(this.addr,!1,t),Me(e,t)}else{if(ye(e,i))return;Y1.set(i),s.uniformMatrix4fv(this.addr,!1,Y1),Me(e,i)}}function u6(s,t){const e=this.cache;e[0]!==t&&(s.uniform1i(this.addr,t),e[0]=t)}function p6(s,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y)&&(s.uniform2i(this.addr,t.x,t.y),e[0]=t.x,e[1]=t.y);else{if(ye(e,t))return;s.uniform2iv(this.addr,t),Me(e,t)}}function m6(s,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z)&&(s.uniform3i(this.addr,t.x,t.y,t.z),e[0]=t.x,e[1]=t.y,e[2]=t.z);else{if(ye(e,t))return;s.uniform3iv(this.addr,t),Me(e,t)}}function f6(s,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z||e[3]!==t.w)&&(s.uniform4i(this.addr,t.x,t.y,t.z,t.w),e[0]=t.x,e[1]=t.y,e[2]=t.z,e[3]=t.w);else{if(ye(e,t))return;s.uniform4iv(this.addr,t),Me(e,t)}}function T6(s,t){const e=this.cache;e[0]!==t&&(s.uniform1ui(this.addr,t),e[0]=t)}function Q6(s,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y)&&(s.uniform2ui(this.addr,t.x,t.y),e[0]=t.x,e[1]=t.y);else{if(ye(e,t))return;s.uniform2uiv(this.addr,t),Me(e,t)}}function g6(s,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z)&&(s.uniform3ui(this.addr,t.x,t.y,t.z),e[0]=t.x,e[1]=t.y,e[2]=t.z);else{if(ye(e,t))return;s.uniform3uiv(this.addr,t),Me(e,t)}}function x6(s,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z||e[3]!==t.w)&&(s.uniform4ui(this.addr,t.x,t.y,t.z,t.w),e[0]=t.x,e[1]=t.y,e[2]=t.z,e[3]=t.w);else{if(ye(e,t))return;s.uniform4uiv(this.addr,t),Me(e,t)}}function da(s){return s.version===0&&(s.compareFunction=Hr,s.needsUpdate=!0),s}function _6(s,t,e){const i=this.cache,a=e.allocateTextureUnit();i[0]!==a&&(s.uniform1i(this.addr,a),i[0]=a);let r;this.type===s.SAMPLER_2D_SHADOW?r=da(r3):r=a3,e.setTexture2D(t||r,a)}function v6(s,t,e){const i=this.cache,a=e.allocateTextureUnit();i[0]!==a&&(s.uniform1i(this.addr,a),i[0]=a),e.setTexture3D(t||d3,a)}function w6(s,t,e){const i=this.cache,a=e.allocateTextureUnit();i[0]!==a&&(s.uniform1i(this.addr,a),i[0]=a);let r;this.type===s.SAMPLER_CUBE_SHADOW?r=da(o3):r=h3,e.setTextureCube(t||r,a)}function y6(s,t,e){const i=this.cache,a=e.allocateTextureUnit();i[0]!==a&&(s.uniform1i(this.addr,a),i[0]=a),e.setTexture2DArray(t||l3,a)}function M6(s){switch(s){case 5126:return a6;case 35664:return r6;case 35665:return o6;case 35666:return l6;case 35674:return d6;case 35675:return h6;case 35676:return c6;case 5124:case 35670:return u6;case 35667:case 35671:return p6;case 35668:case 35672:return m6;case 35669:case 35673:return f6;case 5125:return T6;case 36294:return Q6;case 36295:return g6;case 36296:return x6;case 35678:case 36198:case 36298:case 36306:case 35682:return _6;case 35679:case 36299:case 36307:return v6;case 35680:case 36300:case 36308:case 36293:return w6;case 36289:case 36303:case 36311:case 36292:return y6}}function E6(s,t){s.uniform1fv(this.addr,t)}function b6(s,t){const e=Ni(t,this.size,2);s.uniform2fv(this.addr,e)}function k6(s,t){const e=Ni(t,this.size,3);s.uniform3fv(this.addr,e)}function S6(s,t){const e=Ni(t,this.size,4);s.uniform4fv(this.addr,e)}function A6(s,t){const e=Ni(t,this.size,4);s.uniformMatrix2fv(this.addr,!1,e)}function C6(s,t){const e=Ni(t,this.size,9);s.uniformMatrix3fv(this.addr,!1,e)}function L6(s,t){const e=Ni(t,this.size,16);s.uniformMatrix4fv(this.addr,!1,e)}function R6(s,t){s.uniform1iv(this.addr,t)}function D6(s,t){s.uniform2iv(this.addr,t)}function H6(s,t){s.uniform3iv(this.addr,t)}function F6(s,t){s.uniform4iv(this.addr,t)}function P6(s,t){s.uniform1uiv(this.addr,t)}function I6(s,t){s.uniform2uiv(this.addr,t)}function N6(s,t){s.uniform3uiv(this.addr,t)}function V6(s,t){s.uniform4uiv(this.addr,t)}function U6(s,t,e){const i=this.cache,a=t.length,r=la(e,a);ye(i,r)||(s.uniform1iv(this.addr,r),Me(i,r));let o;this.type===s.SAMPLER_2D_SHADOW?o=da(r3):o=a3;for(let l=0;l!==a;++l)e.setTexture2D(t[l]||o,r[l])}function B6(s,t,e){const i=this.cache,a=t.length,r=la(e,a);ye(i,r)||(s.uniform1iv(this.addr,r),Me(i,r));for(let o=0;o!==a;++o)e.setTexture3D(t[o]||d3,r[o])}function O6(s,t,e){const i=this.cache,a=t.length,r=la(e,a);ye(i,r)||(s.uniform1iv(this.addr,r),Me(i,r));let o;this.type===s.SAMPLER_CUBE_SHADOW?o=da(o3):o=h3;for(let l=0;l!==a;++l)e.setTextureCube(t[l]||o,r[l])}function z6(s,t,e){const i=this.cache,a=t.length,r=la(e,a);ye(i,r)||(s.uniform1iv(this.addr,r),Me(i,r));for(let o=0;o!==a;++o)e.setTexture2DArray(t[o]||l3,r[o])}function G6(s){switch(s){case 5126:return E6;case 35664:return b6;case 35665:return k6;case 35666:return S6;case 35674:return A6;case 35675:return C6;case 35676:return L6;case 5124:case 35670:return R6;case 35667:case 35671:return D6;case 35668:case 35672:return H6;case 35669:case 35673:return F6;case 5125:return P6;case 36294:return I6;case 36295:return N6;case 36296:return V6;case 35678:case 36198:case 36298:case 36306:case 35682:return U6;case 35679:case 36299:case 36307:return B6;case 35680:case 36300:case 36308:case 36293:return O6;case 36289:case 36303:case 36311:case 36292:return z6}}class Z6{constructor(t,e,i){this.id=t,this.addr=i,this.cache=[],this.type=e.type,this.setValue=M6(e.type)}}class W6{constructor(t,e,i){this.id=t,this.addr=i,this.cache=[],this.type=e.type,this.size=e.size,this.setValue=G6(e.type)}}class X6{constructor(t){this.id=t,this.seq=[],this.map={}}setValue(t,e,i){const a=this.seq;for(let r=0,o=a.length;r!==o;++r){const l=a[r];l.setValue(t,e[l.id],i)}}}const Wa=/(\w+)(\])?(\[|\.)?/g;function $1(s,t){s.seq.push(t),s.map[t.id]=t}function q6(s,t,e){const i=s.name,a=i.length;for(Wa.lastIndex=0;;){const r=Wa.exec(i),o=Wa.lastIndex;let l=r[1];const h=r[2]==="]",d=r[3];if(h&&(l=l|0),d===void 0||d==="["&&o+2===a){$1(e,d===void 0?new Z6(l,s,t):new W6(l,s,t));break}else{let T=e.map[l];T===void 0&&(T=new X6(l),$1(e,T)),e=T}}}class Zs{constructor(t,e){this.seq=[],this.map={};const i=t.getProgramParameter(e,t.ACTIVE_UNIFORMS);for(let o=0;o<i;++o){const l=t.getActiveUniform(e,o),h=t.getUniformLocation(e,l.name);q6(l,h,this)}const a=[],r=[];for(const o of this.seq)o.type===t.SAMPLER_2D_SHADOW||o.type===t.SAMPLER_CUBE_SHADOW||o.type===t.SAMPLER_2D_ARRAY_SHADOW?a.push(o):r.push(o);a.length>0&&(this.seq=a.concat(r))}setValue(t,e,i,a){const r=this.map[e];r!==void 0&&r.setValue(t,i,a)}setOptional(t,e,i){const a=e[i];a!==void 0&&this.setValue(t,i,a)}static upload(t,e,i,a){for(let r=0,o=e.length;r!==o;++r){const l=e[r],h=i[l.id];h.needsUpdate!==!1&&l.setValue(t,h.value,a)}}static seqWithValue(t,e){const i=[];for(let a=0,r=t.length;a!==r;++a){const o=t[a];o.id in e&&i.push(o)}return i}}function tr(s,t,e){const i=s.createShader(t);return s.shaderSource(i,e),s.compileShader(i),i}const j6=37297;let Y6=0;function J6(s,t){const e=s.split(`
`),i=[],a=Math.max(t-6,0),r=Math.min(t+6,e.length);for(let o=a;o<r;o++){const l=o+1;i.push(`${l===t?">":" "} ${l}: ${e[o]}`)}return i.join(`
`)}const er=new Ot;function K6(s){ee._getMatrix(er,ee.workingColorSpace,s);const t=`mat3( ${er.elements.map(e=>e.toFixed(4))} )`;switch(ee.getTransfer(s)){case js:return[t,"LinearTransferOETF"];case le:return[t,"sRGBTransferOETF"];default:return Ut("WebGLProgram: Unsupported color space: ",s),[t,"LinearTransferOETF"]}}function nr(s,t,e){const i=s.getShaderParameter(t,s.COMPILE_STATUS),r=(s.getShaderInfoLog(t)||"").trim();if(i&&r==="")return"";const o=/ERROR: 0:(\d+)/.exec(r);if(o){const l=parseInt(o[1]);return e.toUpperCase()+`

`+r+`

`+J6(s.getShaderSource(t),l)}else return r}function $6(s,t){const e=K6(t);return[`vec4 ${s}( vec4 value ) {`,`	return ${e[1]}( vec4( ${e[0]} * value.rgb, value.a ) );`,"}"].join(`
`)}const t5={[Qr]:"Linear",[gr]:"Reinhard",[xr]:"Cineon",[_r]:"ACESFilmic",[wr]:"AgX",[yr]:"Neutral",[vr]:"Custom"};function e5(s,t){const e=t5[t];return e===void 0?(Ut("WebGLProgram: Unsupported toneMapping:",t),"vec3 "+s+"( vec3 color ) { return LinearToneMapping( color ); }"):"vec3 "+s+"( vec3 color ) { return "+e+"ToneMapping( color ); }"}const Is=new N;function n5(){ee.getLuminanceCoefficients(Is);const s=Is.x.toFixed(4),t=Is.y.toFixed(4),e=Is.z.toFixed(4);return["float luminance( const in vec3 rgb ) {",`	const vec3 weights = vec3( ${s}, ${t}, ${e} );`,"	return dot( weights, rgb );","}"].join(`
`)}function i5(s){return[s.extensionClipCullDistance?"#extension GL_ANGLE_clip_cull_distance : require":"",s.extensionMultiDraw?"#extension GL_ANGLE_multi_draw : require":""].filter(Ji).join(`
`)}function s5(s){const t=[];for(const e in s){const i=s[e];i!==!1&&t.push("#define "+e+" "+i)}return t.join(`
`)}function a5(s,t){const e={},i=s.getProgramParameter(t,s.ACTIVE_ATTRIBUTES);for(let a=0;a<i;a++){const r=s.getActiveAttrib(t,a),o=r.name;let l=1;r.type===s.FLOAT_MAT2&&(l=2),r.type===s.FLOAT_MAT3&&(l=3),r.type===s.FLOAT_MAT4&&(l=4),e[o]={type:r.type,location:s.getAttribLocation(t,o),locationSize:l}}return e}function Ji(s){return s!==""}function ir(s,t){const e=t.numSpotLightShadows+t.numSpotLightMaps-t.numSpotLightShadowsWithMaps;return s.replace(/NUM_SUN_LIGHTS/g,t.numSunLights).replace(/NUM_DIR_LIGHTS/g,t.numDirLights).replace(/NUM_SPOT_LIGHTS/g,t.numSpotLights).replace(/NUM_SPOT_LIGHT_MAPS/g,t.numSpotLightMaps).replace(/NUM_SPOT_LIGHT_COORDS/g,e).replace(/NUM_RECT_AREA_LIGHTS/g,t.numRectAreaLights).replace(/NUM_POINT_LIGHTS/g,t.numPointLights).replace(/NUM_HEMI_LIGHTS/g,t.numHemiLights).replace(/NUM_SUN_LIGHT_SHADOWS/g,t.numSunLightShadows).replace(/NUM_DIR_LIGHT_SHADOWS/g,t.numDirLightShadows).replace(/NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS/g,t.numSpotLightShadowsWithMaps).replace(/NUM_SPOT_LIGHT_SHADOWS/g,t.numSpotLightShadows).replace(/NUM_POINT_LIGHT_SHADOWS/g,t.numPointLightShadows).replace(/NUM_LIGHT_PROBE_GRIDS/g,t.numLightProbeGrids)}function sr(s,t){return s.replace(/NUM_CLIPPING_PLANES/g,t.numClippingPlanes).replace(/UNION_CLIPPING_PLANES/g,t.numClippingPlanes-t.numClipIntersection)}const r5=/^[ \t]*#include +<([\w\d./]+)>/gm;function P2(s){return s.replace(r5,o5)}function o5(s,t){const e=jt[t];if(e===void 0)throw new Error("THREE.WebGLProgram: Can not resolve #include <"+t+">");return P2(e)}const l5=/#pragma unroll_loop_start\s+for\s*\(\s*int\s+i\s*=\s*(\d+)\s*;\s*i\s*<\s*(\d+)\s*;\s*i\s*\+\+\s*\)\s*{([\s\S]+?)}\s+#pragma unroll_loop_end/g;function ar(s){return s.replace(l5,d5)}function d5(s,t,e,i){let a="";for(let r=parseInt(t);r<parseInt(e);r++)a+=i.replace(/\[\s*i\s*\]/g,"[ "+r+" ]").replace(/UNROLLED_LOOP_INDEX/g,r);return a}function rr(s){let t=`precision ${s.precision} float;
	precision ${s.precision} int;
	precision ${s.precision} sampler2D;
	precision ${s.precision} samplerCube;
	precision ${s.precision} sampler3D;
	precision ${s.precision} sampler2DArray;
	precision ${s.precision} sampler2DShadow;
	precision ${s.precision} samplerCubeShadow;
	precision ${s.precision} sampler2DArrayShadow;
	precision ${s.precision} isampler2D;
	precision ${s.precision} isampler3D;
	precision ${s.precision} isamplerCube;
	precision ${s.precision} isampler2DArray;
	precision ${s.precision} usampler2D;
	precision ${s.precision} usampler3D;
	precision ${s.precision} usamplerCube;
	precision ${s.precision} usampler2DArray;
	`;return s.precision==="highp"?t+=`
#define HIGH_PRECISION`:s.precision==="mediump"?t+=`
#define MEDIUM_PRECISION`:s.precision==="lowp"&&(t+=`
#define LOW_PRECISION`),t}const h5={[Ns]:"SHADOWMAP_TYPE_PCF",[Yi]:"SHADOWMAP_TYPE_VSM"};function c5(s){return h5[s.shadowMapType]||"SHADOWMAP_TYPE_BASIC"}const u5={[ts]:"ENVMAP_MODE_REFRACTION"};function p5(s){return s.envMap===!1?"ENVMAP_MODE_REFLECTION":u5[s.envMapMode]||"ENVMAP_MODE_REFLECTION"}const m5={[Tr]:"ENVMAP_BLENDING_MULTIPLY",[$3]:"ENVMAP_BLENDING_MIX",[to]:"ENVMAP_BLENDING_ADD"};function f5(s){return s.envMap===!1?"ENVMAP_BLENDING_NONE":m5[s.combine]||"ENVMAP_BLENDING_NONE"}function T5(s,t,e,i){const a=s.getContext(),r=e.defines;let o=e.vertexShader,l=e.fragmentShader;const h=c5(e),d=e.envMapPMREM===!0?"ENVMAP_TYPE_PMREM":"ENVMAP_TYPE_CUBE",p=p5(e),T=f5(e),u=i5(e),f=s5(r),x=a.createProgram();let w,m,c=e.glslVersion?"#version "+e.glslVersion+`
`:"";e.isRawShaderMaterial?(w=["#define SHADER_TYPE "+e.shaderType,"#define SHADER_NAME "+e.shaderName,f].filter(Ji).join(`
`),w.length>0&&(w+=`
`),m=["#define SHADER_TYPE "+e.shaderType,"#define SHADER_NAME "+e.shaderName,f].filter(Ji).join(`
`),m.length>0&&(m+=`
`)):(w=[rr(e),"#define SHADER_TYPE "+e.shaderType,"#define SHADER_NAME "+e.shaderName,f,e.extensionClipCullDistance?"#define USE_CLIP_DISTANCE":"",e.batching?"#define USE_BATCHING":"",e.batchingColor?"#define USE_BATCHING_COLOR":"",e.instancing?"#define USE_INSTANCING":"",e.instancingColor?"#define USE_INSTANCING_COLOR":"",e.instancingMorph?"#define USE_INSTANCING_MORPH":"",e.useFog&&e.fog?"#define USE_FOG":"",e.useFog&&e.fogExp2?"#define FOG_EXP2":"",e.map?"#define USE_MAP":"",e.envMap?"#define USE_ENVMAP":"",e.envMap?"#define "+p:"",e.lightMap?"#define USE_LIGHTMAP":"",e.aoMap?"#define USE_AOMAP":"",e.bumpMap?"#define USE_BUMPMAP":"",e.normalMap?"#define USE_NORMALMAP":"",e.normalMapObjectSpace?"#define USE_NORMALMAP_OBJECTSPACE":"",e.normalMapTangentSpace?"#define USE_NORMALMAP_TANGENTSPACE":"",e.displacementMap?"#define USE_DISPLACEMENTMAP":"",e.emissiveMap?"#define USE_EMISSIVEMAP":"",e.anisotropy?"#define USE_ANISOTROPY":"",e.anisotropyMap?"#define USE_ANISOTROPYMAP":"",e.clearcoatMap?"#define USE_CLEARCOATMAP":"",e.clearcoatRoughnessMap?"#define USE_CLEARCOAT_ROUGHNESSMAP":"",e.clearcoatNormalMap?"#define USE_CLEARCOAT_NORMALMAP":"",e.diffuseRoughnessMap?"#define USE_DIFFUSE_ROUGHNESSMAP":"",e.iridescenceMap?"#define USE_IRIDESCENCEMAP":"",e.iridescenceThicknessMap?"#define USE_IRIDESCENCE_THICKNESSMAP":"",e.specularMap?"#define USE_SPECULARMAP":"",e.specularColorMap?"#define USE_SPECULAR_COLORMAP":"",e.specularIntensityMap?"#define USE_SPECULAR_INTENSITYMAP":"",e.roughnessMap?"#define USE_ROUGHNESSMAP":"",e.metalnessMap?"#define USE_METALNESSMAP":"",e.alphaMap?"#define USE_ALPHAMAP":"",e.alphaHash?"#define USE_ALPHAHASH":"",e.transmission?"#define USE_TRANSMISSION":"",e.transmissionMap?"#define USE_TRANSMISSIONMAP":"",e.thicknessMap?"#define USE_THICKNESSMAP":"",e.sheenColorMap?"#define USE_SHEEN_COLORMAP":"",e.sheenRoughnessMap?"#define USE_SHEEN_ROUGHNESSMAP":"",e.mapUv?"#define MAP_UV "+e.mapUv:"",e.alphaMapUv?"#define ALPHAMAP_UV "+e.alphaMapUv:"",e.lightMapUv?"#define LIGHTMAP_UV "+e.lightMapUv:"",e.aoMapUv?"#define AOMAP_UV "+e.aoMapUv:"",e.emissiveMapUv?"#define EMISSIVEMAP_UV "+e.emissiveMapUv:"",e.bumpMapUv?"#define BUMPMAP_UV "+e.bumpMapUv:"",e.normalMapUv?"#define NORMALMAP_UV "+e.normalMapUv:"",e.displacementMapUv?"#define DISPLACEMENTMAP_UV "+e.displacementMapUv:"",e.metalnessMapUv?"#define METALNESSMAP_UV "+e.metalnessMapUv:"",e.roughnessMapUv?"#define ROUGHNESSMAP_UV "+e.roughnessMapUv:"",e.anisotropyMapUv?"#define ANISOTROPYMAP_UV "+e.anisotropyMapUv:"",e.clearcoatMapUv?"#define CLEARCOATMAP_UV "+e.clearcoatMapUv:"",e.clearcoatNormalMapUv?"#define CLEARCOAT_NORMALMAP_UV "+e.clearcoatNormalMapUv:"",e.clearcoatRoughnessMapUv?"#define CLEARCOAT_ROUGHNESSMAP_UV "+e.clearcoatRoughnessMapUv:"",e.diffuseRoughnessMapUv?"#define DIFFUSE_ROUGHNESSMAP_UV "+e.diffuseRoughnessMapUv:"",e.iridescenceMapUv?"#define IRIDESCENCEMAP_UV "+e.iridescenceMapUv:"",e.iridescenceThicknessMapUv?"#define IRIDESCENCE_THICKNESSMAP_UV "+e.iridescenceThicknessMapUv:"",e.sheenColorMapUv?"#define SHEEN_COLORMAP_UV "+e.sheenColorMapUv:"",e.sheenRoughnessMapUv?"#define SHEEN_ROUGHNESSMAP_UV "+e.sheenRoughnessMapUv:"",e.specularMapUv?"#define SPECULARMAP_UV "+e.specularMapUv:"",e.specularColorMapUv?"#define SPECULAR_COLORMAP_UV "+e.specularColorMapUv:"",e.specularIntensityMapUv?"#define SPECULAR_INTENSITYMAP_UV "+e.specularIntensityMapUv:"",e.transmissionMapUv?"#define TRANSMISSIONMAP_UV "+e.transmissionMapUv:"",e.thicknessMapUv?"#define THICKNESSMAP_UV "+e.thicknessMapUv:"",e.vertexTangents&&e.flatShading===!1?"#define USE_TANGENT":"",e.vertexNormals?"#define HAS_NORMAL":"",e.vertexColors?"#define USE_COLOR":"",e.vertexAlphas?"#define USE_COLOR_ALPHA":"",e.vertexUv1s?"#define USE_UV1":"",e.vertexUv2s?"#define USE_UV2":"",e.vertexUv3s?"#define USE_UV3":"",e.pointsUvs?"#define USE_POINTS_UV":"",e.flatShading?"#define FLAT_SHADED":"",e.skinning?"#define USE_SKINNING":"",e.morphTargets?"#define USE_MORPHTARGETS":"",e.morphNormals&&e.flatShading===!1?"#define USE_MORPHNORMALS":"",e.morphColors?"#define USE_MORPHCOLORS":"",e.morphTargetsCount>0?"#define MORPHTARGETS_TEXTURE_STRIDE "+e.morphTextureStride:"",e.morphTargetsCount>0?"#define MORPHTARGETS_COUNT "+e.morphTargetsCount:"",e.doubleSided?"#define DOUBLE_SIDED":"",e.flipSided?"#define FLIP_SIDED":"",e.shadowMapEnabled?"#define USE_SHADOWMAP":"",e.shadowMapEnabled?"#define "+h:"",e.sizeAttenuation?"#define USE_SIZEATTENUATION":"",e.numLightProbes>0?"#define USE_LIGHT_PROBES":"",e.logarithmicDepthBuffer?"#define USE_LOGARITHMIC_DEPTH_BUFFER":"",e.reversedDepthBuffer?"#define USE_REVERSED_DEPTH_BUFFER":"","uniform mat4 modelMatrix;","uniform mat4 modelViewMatrix;","uniform mat4 projectionMatrix;","uniform mat4 viewMatrix;","uniform mat3 normalMatrix;","uniform vec3 cameraPosition;","uniform bool isOrthographic;","#ifdef USE_INSTANCING","	attribute mat4 instanceMatrix;","#endif","#ifdef USE_INSTANCING_COLOR","	attribute vec3 instanceColor;","#endif","#ifdef USE_INSTANCING_MORPH","	uniform sampler2D morphTexture;","#endif","attribute vec3 position;","attribute vec3 normal;","attribute vec2 uv;","#ifdef USE_UV1","	attribute vec2 uv1;","#endif","#ifdef USE_UV2","	attribute vec2 uv2;","#endif","#ifdef USE_UV3","	attribute vec2 uv3;","#endif","#ifdef USE_TANGENT","	attribute vec4 tangent;","#endif","#if defined( USE_COLOR_ALPHA )","	attribute vec4 color;","#elif defined( USE_COLOR )","	attribute vec3 color;","#endif","#ifdef USE_SKINNING","	attribute vec4 skinIndex;","	attribute vec4 skinWeight;","#endif",`
`].filter(Ji).join(`
`),m=[rr(e),"#define SHADER_TYPE "+e.shaderType,"#define SHADER_NAME "+e.shaderName,f,e.useFog&&e.fog?"#define USE_FOG":"",e.useFog&&e.fogExp2?"#define FOG_EXP2":"",e.alphaToCoverage?"#define ALPHA_TO_COVERAGE":"",e.map?"#define USE_MAP":"",e.matcap?"#define USE_MATCAP":"",e.envMap?"#define USE_ENVMAP":"",e.envMap?"#define "+d:"",e.envMap?"#define "+p:"",e.envMap?"#define "+T:"",e.envMapPMREM?"#define ENVMAP_MAX_LOD "+e.envMapMaxLod+".0":"",e.envMapPMREM?"#define ENVMAP_SIZE "+e.envMapSize+".0":"",e.lightMap?"#define USE_LIGHTMAP":"",e.aoMap?"#define USE_AOMAP":"",e.bumpMap?"#define USE_BUMPMAP":"",e.normalMap?"#define USE_NORMALMAP":"",e.normalMapObjectSpace?"#define USE_NORMALMAP_OBJECTSPACE":"",e.normalMapTangentSpace?"#define USE_NORMALMAP_TANGENTSPACE":"",e.packedNormalMap?"#define USE_PACKED_NORMALMAP":"",e.emissiveMap?"#define USE_EMISSIVEMAP":"",e.anisotropy?"#define USE_ANISOTROPY":"",e.anisotropyMap?"#define USE_ANISOTROPYMAP":"",e.clearcoat?"#define USE_CLEARCOAT":"",e.clearcoatMap?"#define USE_CLEARCOATMAP":"",e.clearcoatRoughnessMap?"#define USE_CLEARCOAT_ROUGHNESSMAP":"",e.clearcoatNormalMap?"#define USE_CLEARCOAT_NORMALMAP":"",e.diffuseRoughness?"#define USE_DIFFUSE_ROUGHNESS":"",e.diffuseRoughnessMap?"#define USE_DIFFUSE_ROUGHNESSMAP":"",e.dispersion?"#define USE_DISPERSION":"",e.retroreflection?"#define USE_RETROREFLECTION":"",e.iridescence?"#define USE_IRIDESCENCE":"",e.iridescenceMap?"#define USE_IRIDESCENCEMAP":"",e.iridescenceThicknessMap?"#define USE_IRIDESCENCE_THICKNESSMAP":"",e.specularMap?"#define USE_SPECULARMAP":"",e.specularColorMap?"#define USE_SPECULAR_COLORMAP":"",e.specularIntensityMap?"#define USE_SPECULAR_INTENSITYMAP":"",e.roughnessMap?"#define USE_ROUGHNESSMAP":"",e.metalnessMap?"#define USE_METALNESSMAP":"",e.alphaMap?"#define USE_ALPHAMAP":"",e.alphaTest?"#define USE_ALPHATEST":"",e.alphaHash?"#define USE_ALPHAHASH":"",e.sheen?"#define USE_SHEEN":"",e.sheenColorMap?"#define USE_SHEEN_COLORMAP":"",e.sheenRoughnessMap?"#define USE_SHEEN_ROUGHNESSMAP":"",e.transmission?"#define USE_TRANSMISSION":"",e.transmissionMap?"#define USE_TRANSMISSIONMAP":"",e.thicknessMap?"#define USE_THICKNESSMAP":"",e.vertexTangents&&e.flatShading===!1?"#define USE_TANGENT":"",e.vertexColors||e.instancingColor?"#define USE_COLOR":"",e.vertexAlphas||e.batchingColor?"#define USE_COLOR_ALPHA":"",e.vertexUv1s?"#define USE_UV1":"",e.vertexUv2s?"#define USE_UV2":"",e.vertexUv3s?"#define USE_UV3":"",e.pointsUvs?"#define USE_POINTS_UV":"",e.gradientMap?"#define USE_GRADIENTMAP":"",e.flatShading?"#define FLAT_SHADED":"",e.doubleSided?"#define DOUBLE_SIDED":"",e.flipSided?"#define FLIP_SIDED":"",e.shadowMapEnabled?"#define USE_SHADOWMAP":"",e.shadowMapEnabled?"#define "+h:"",e.premultipliedAlpha?"#define PREMULTIPLIED_ALPHA":"",e.numLightProbes>0?"#define USE_LIGHT_PROBES":"",e.decodeVideoTexture?"#define DECODE_VIDEO_TEXTURE":"",e.decodeVideoTextureEmissive?"#define DECODE_VIDEO_TEXTURE_EMISSIVE":"",e.logarithmicDepthBuffer?"#define USE_LOGARITHMIC_DEPTH_BUFFER":"",e.reversedDepthBuffer?"#define USE_REVERSED_DEPTH_BUFFER":"","uniform mat4 viewMatrix;","uniform vec3 cameraPosition;","uniform bool isOrthographic;",e.toneMapping!==Ln?"#define TONE_MAPPING":"",e.toneMapping!==Ln?jt.tonemapping_pars_fragment:"",e.toneMapping!==Ln?e5("toneMapping",e.toneMapping):"",e.dithering?"#define DITHERING":"",e.opaque?"#define OPAQUE":"",jt.colorspace_pars_fragment,$6("linearToOutputTexel",e.outputColorSpace),n5(),e.useDepthPacking?"#define DEPTH_PACKING "+e.depthPacking:"",`
`].filter(Ji).join(`
`)),o=P2(o),o=ir(o,e),o=sr(o,e),l=P2(l),l=ir(l,e),l=sr(l,e),o=ar(o),l=ar(l),e.isRawShaderMaterial!==!0&&(c=`#version 300 es
`,w=[u,"#define attribute in","#define varying out","#define texture2D texture"].join(`
`)+`
`+w,m=["#define varying in",e.glslVersion===T1?"":"layout(location = 0) out highp vec4 pc_fragColor;",e.glslVersion===T1?"":"#define gl_FragColor pc_fragColor","#define gl_FragDepthEXT gl_FragDepth","#define texture2D texture","#define textureCube texture","#define texture2DProj textureProj","#define texture2DLodEXT textureLod","#define texture2DProjLodEXT textureProjLod","#define textureCubeLodEXT textureLod","#define texture2DGradEXT textureGrad","#define texture2DProjGradEXT textureProjGrad","#define textureCubeGradEXT textureGrad"].join(`
`)+`
`+m);const M=c+w+o,S=c+m+l,E=tr(a,a.VERTEX_SHADER,M),A=tr(a,a.FRAGMENT_SHADER,S);a.attachShader(x,E),a.attachShader(x,A),e.index0AttributeName!==void 0?a.bindAttribLocation(x,0,e.index0AttributeName):e.hasPositionAttribute===!0&&a.bindAttribLocation(x,0,"position"),a.linkProgram(x);function k(R){if(s.debug.checkShaderErrors){const H=a.getProgramInfoLog(x)||"",P=a.getShaderInfoLog(E)||"",z=a.getShaderInfoLog(A)||"",L=H.trim(),G=P.trim(),q=z.trim();let O=!0,rt=!0;if(a.getProgramParameter(x,a.LINK_STATUS)===!1)if(O=!1,typeof s.debug.onShaderError=="function")s.debug.onShaderError(a,x,E,A);else{const W=nr(a,E,"vertex"),X=nr(a,A,"fragment");ae("WebGLProgram: Shader Error "+a.getError()+" - VALIDATE_STATUS "+a.getProgramParameter(x,a.VALIDATE_STATUS)+`

Material Name: `+R.name+`
Material Type: `+R.type+`

Program Info Log: `+L+`
`+W+`
`+X)}else L!==""?Ut("WebGLProgram: Program Info Log:",L):(G===""||q==="")&&(rt=!1);rt&&(R.diagnostics={runnable:O,programLog:L,vertexShader:{log:G,prefix:w},fragmentShader:{log:q,prefix:m}})}a.deleteShader(E),a.deleteShader(A),Q=new Zs(a,x),y=a5(a,x)}let Q;this.getUniforms=function(){return Q===void 0&&k(this),Q};let y;this.getAttributes=function(){return y===void 0&&k(this),y};let I=e.rendererExtensionParallelShaderCompile===!1;return this.isReady=function(){return I===!1&&(I=a.getProgramParameter(x,j6)),I},this.destroy=function(){i.releaseStatesOfProgram(this),a.deleteProgram(x),this.program=void 0},this.type=e.shaderType,this.name=e.shaderName,this.id=Y6++,this.cacheKey=t,this.usedTimes=1,this.program=x,this.vertexShader=E,this.fragmentShader=A,this}let Q5=0;class g5{constructor(){this.shaderCache=new Map,this.materialCache=new Map}update(t,e,i){const a=this._getShaderCacheForMaterial(t);return a.has(e)===!1&&(a.add(e),e.usedTimes++),a.has(i)===!1&&(a.add(i),i.usedTimes++),this}remove(t){const e=this.materialCache.get(t);for(const i of e)i.usedTimes--,i.usedTimes===0&&this.shaderCache.delete(i.code);return this.materialCache.delete(t),this}getVertexShaderStage(t){return this._getShaderStage(t.vertexShader)}getFragmentShaderStage(t){return this._getShaderStage(t.fragmentShader)}dispose(){this.shaderCache.clear(),this.materialCache.clear()}_getShaderCacheForMaterial(t){const e=this.materialCache;let i=e.get(t);return i===void 0&&(i=new Set,e.set(t,i)),i}_getShaderStage(t){const e=this.shaderCache;let i=e.get(t);return i===void 0&&(i=new x5(t),e.set(t,i)),i}}class x5{constructor(t){this.id=Q5++,this.code=t,this.usedTimes=0}}function _5(s){return s===oi||s===Ws||s===Xs}function v5(s,t,e,i,a,r){const o=new Ur,l=new g5,h=new Set,d=[],p=new Map,T=i.logarithmicDepthBuffer,u={MeshDepthMaterial:"depth",MeshDistanceMaterial:"distance",MeshNormalMaterial:"normal",MeshBasicMaterial:"basic",MeshLambertMaterial:"lambert",MeshPhongMaterial:"phong",MeshToonMaterial:"toon",MeshStandardMaterial:"physical",MeshPhysicalMaterial:"physical",MeshMatcapMaterial:"matcap",LineBasicMaterial:"basic",LineDashedMaterial:"dashed",PointsMaterial:"points",ShadowMaterial:"shadow",SpriteMaterial:"sprite"};function f(Q){return h.add(Q),Q===0?"uv":`uv${Q}`}function x(Q,y,I,R,H,P){const z=R.fog,L=H.geometry,G=Q.isMeshStandardMaterial||Q.isMeshLambertMaterial||Q.isMeshPhongMaterial?R.environment:null,q=Q.isMeshStandardMaterial||Q.isMeshLambertMaterial&&!Q.envMap||Q.isMeshPhongMaterial&&!Q.envMap,O=t.get(Q.envMap||G,q),rt=u[Q.type];let W=i.precision;Q.precision!==null&&(W=i.getMaxPrecision(Q.precision),W!==Q.precision&&Ut("WebGLProgram.getParameters:",Q.precision,"not supported, using",W,"instead."));const X=L.morphAttributes.position||L.morphAttributes.normal||L.morphAttributes.color,st=X!==void 0?X.length:0;let Mt=0;L.morphAttributes.position!==void 0&&(Mt=1),L.morphAttributes.normal!==void 0&&(Mt=2),L.morphAttributes.color!==void 0&&(Mt=3);let Dt,Y,xt,Et;if(rt){const vt=fn[rt];Dt=vt.vertexShader,Y=vt.fragmentShader}else{Dt=Q.vertexShader,Y=Q.fragmentShader;const vt=l.getVertexShaderStage(Q),oe=l.getFragmentShaderStage(Q);l.update(Q,vt,oe),xt=vt.id,Et=oe.id}const it=s.getRenderTarget(),at=s.state.buffers.depth.getReversed(),bt=H.isInstancedMesh===!0,Zt=H.isBatchedMesh===!0,kt=!!Q.map,Nt=!!Q.matcap,Pt=!!O,Rt=Pt&&O.isPMREMTexture===!0,zt=!!Q.aoMap,ie=!!Q.lightMap,ge=!!Q.bumpMap&&Q.wireframe===!1,de=!!Q.normalMap,cn=!!Q.displacementMap,Ee=!!Q.emissiveMap,je=!!Q.metalnessMap,Ye=!!Q.roughnessMap,Je=Q.anisotropy>0,F=Q.clearcoat>0,Ke=Q.diffuseRoughness>0,me=Q.dispersion>0,fe=Q.retroreflectivity>0,_t=Q.iridescence>0,we=Q.sheen>0,It=Q.transmission>0,Bt=Je&&!!Q.anisotropyMap,b=F&&!!Q.clearcoatMap,g=F&&!!Q.clearcoatNormalMap,U=F&&!!Q.clearcoatRoughnessMap,ot=Ke&&!!Q.diffuseRoughnessMap,tt=_t&&!!Q.iridescenceMap,ut=_t&&!!Q.iridescenceThicknessMap,Qt=we&&!!Q.sheenColorMap,J=we&&!!Q.sheenRoughnessMap,K=!!Q.specularMap,mt=!!Q.specularColorMap,C=!!Q.specularIntensityMap,$=It&&!!Q.transmissionMap,j=It&&!!Q.thicknessMap,ft=!!Q.gradientMap,ht=!!Q.alphaMap,pt=Q.alphaTest>0,Ht=!!Q.alphaHash,qt=!!Q.extensions;let lt=Ln;Q.toneMapped&&(it===null||it.isXRRenderTarget===!0)&&(lt=s.toneMapping);const Ft=Rt?O.isCompressedCubeTexture?O.image[0].mipmaps:O.mipmaps:null,Xt={shaderID:rt,shaderType:Q.type,shaderName:Q.name,vertexShader:Dt,fragmentShader:Y,defines:Q.defines,customVertexShaderID:xt,customFragmentShaderID:Et,isRawShaderMaterial:Q.isRawShaderMaterial===!0,glslVersion:Q.glslVersion,precision:W,batching:Zt,batchingColor:Zt&&H._colorsTexture!==null,instancing:bt,instancingColor:bt&&H.instanceColor!==null,instancingMorph:bt&&H.morphTexture!==null,outputColorSpace:it===null?s.outputColorSpace:it.isXRRenderTarget===!0?it.texture.colorSpace:ee.workingColorSpace,alphaToCoverage:!!Q.alphaToCoverage,map:kt,matcap:Nt,envMap:Pt,envMapMode:Pt&&O.mapping,envMapPMREM:Rt,envMapMaxLod:Rt?Ft.length-1:null,envMapSize:Rt?Ft[0].width:null,aoMap:zt,lightMap:ie,bumpMap:ge,normalMap:de,displacementMap:cn,emissiveMap:Ee,normalMapObjectSpace:de&&Q.normalMapType===io,normalMapTangentSpace:de&&Q.normalMapType===D2,packedNormalMap:de&&Q.normalMapType===D2&&_5(Q.normalMap.format),metalnessMap:je,roughnessMap:Ye,anisotropy:Je,anisotropyMap:Bt,clearcoat:F,clearcoatMap:b,clearcoatNormalMap:g,clearcoatRoughnessMap:U,diffuseRoughness:Ke,diffuseRoughnessMap:ot,dispersion:me,retroreflection:fe,iridescence:_t,iridescenceMap:tt,iridescenceThicknessMap:ut,sheen:we,sheenColorMap:Qt,sheenRoughnessMap:J,specularMap:K,specularColorMap:mt,specularIntensityMap:C,transmission:It,transmissionMap:$,thicknessMap:j,gradientMap:ft,opaque:Q.transparent===!1&&Q.blending===Ki&&Q.alphaToCoverage===!1,alphaMap:ht,alphaTest:pt,alphaHash:Ht,combine:Q.combine,mapUv:kt&&f(Q.map.channel),aoMapUv:zt&&f(Q.aoMap.channel),lightMapUv:ie&&f(Q.lightMap.channel),bumpMapUv:ge&&f(Q.bumpMap.channel),normalMapUv:de&&f(Q.normalMap.channel),displacementMapUv:cn&&f(Q.displacementMap.channel),emissiveMapUv:Ee&&f(Q.emissiveMap.channel),metalnessMapUv:je&&f(Q.metalnessMap.channel),roughnessMapUv:Ye&&f(Q.roughnessMap.channel),anisotropyMapUv:Bt&&f(Q.anisotropyMap.channel),clearcoatMapUv:b&&f(Q.clearcoatMap.channel),clearcoatNormalMapUv:g&&f(Q.clearcoatNormalMap.channel),clearcoatRoughnessMapUv:U&&f(Q.clearcoatRoughnessMap.channel),diffuseRoughnessMapUv:ot&&f(Q.diffuseRoughnessMap.channel),iridescenceMapUv:tt&&f(Q.iridescenceMap.channel),iridescenceThicknessMapUv:ut&&f(Q.iridescenceThicknessMap.channel),sheenColorMapUv:Qt&&f(Q.sheenColorMap.channel),sheenRoughnessMapUv:J&&f(Q.sheenRoughnessMap.channel),specularMapUv:K&&f(Q.specularMap.channel),specularColorMapUv:mt&&f(Q.specularColorMap.channel),specularIntensityMapUv:C&&f(Q.specularIntensityMap.channel),transmissionMapUv:$&&f(Q.transmissionMap.channel),thicknessMapUv:j&&f(Q.thicknessMap.channel),alphaMapUv:ht&&f(Q.alphaMap.channel),vertexTangents:!!L.attributes.tangent&&(de||Je),vertexNormals:!!L.attributes.normal,vertexColors:Q.vertexColors,vertexAlphas:Q.vertexColors===!0&&!!L.attributes.color&&L.attributes.color.itemSize===4,pointsUvs:H.isPoints===!0&&!!L.attributes.uv&&(kt||ht),fog:!!z,useFog:Q.fog===!0,fogExp2:!!z&&z.isFogExp2,flatShading:Q.wireframe===!1&&(Q.flatShading===!0||L.attributes.normal===void 0&&de===!1&&(Q.isMeshLambertMaterial||Q.isMeshPhongMaterial||Q.isMeshStandardMaterial||Q.isMeshPhysicalMaterial)),sizeAttenuation:Q.sizeAttenuation===!0,logarithmicDepthBuffer:T,reversedDepthBuffer:at,skinning:H.isSkinnedMesh===!0,hasPositionAttribute:L.attributes.position!==void 0,morphTargets:L.morphAttributes.position!==void 0,morphNormals:L.morphAttributes.normal!==void 0,morphColors:L.morphAttributes.color!==void 0,morphTargetsCount:st,morphTextureStride:Mt,numSunLights:y.sun.length,numDirLights:y.directional.length,numPointLights:y.point.length,numSpotLights:y.spot.length,numSpotLightMaps:y.spotLightMap.length,numRectAreaLights:y.rectArea.length,numHemiLights:y.hemi.length,numSunLightShadows:y.sunShadowMap.length,numDirLightShadows:y.directionalShadowMap.length,numPointLightShadows:y.pointShadowMap.length,numSpotLightShadows:y.spotShadowMap.length,numSpotLightShadowsWithMaps:y.numSpotLightShadowsWithMaps,numLightProbes:y.numLightProbes,numLightProbeGrids:P.filter(vt=>vt.texture!==null).length,numClippingPlanes:r.numPlanes,numClipIntersection:r.numIntersection,dithering:Q.dithering,shadowMapEnabled:s.shadowMap.enabled&&I.length>0,shadowMapType:s.shadowMap.type,toneMapping:lt,decodeVideoTexture:kt&&Q.map.isVideoTexture===!0&&ee.getTransfer(Q.map.colorSpace)===le,decodeVideoTextureEmissive:Ee&&Q.emissiveMap.isVideoTexture===!0&&ee.getTransfer(Q.emissiveMap.colorSpace)===le,premultipliedAlpha:Q.premultipliedAlpha,doubleSided:Q.side===An,flipSided:Q.side===Ge,useDepthPacking:Q.depthPacking>=0,depthPacking:Q.depthPacking||0,index0AttributeName:Q.index0AttributeName,extensionClipCullDistance:qt&&Q.extensions.clipCullDistance===!0&&e.has("WEBGL_clip_cull_distance"),extensionMultiDraw:(qt&&Q.extensions.multiDraw===!0||Zt)&&e.has("WEBGL_multi_draw"),rendererExtensionParallelShaderCompile:e.has("KHR_parallel_shader_compile"),customProgramCacheKey:Q.customProgramCacheKey()};return Xt.vertexUv1s=h.has(1),Xt.vertexUv2s=h.has(2),Xt.vertexUv3s=h.has(3),h.clear(),Xt}function w(Q){const y=[];if(Q.shaderID?y.push(Q.shaderID):(y.push(Q.customVertexShaderID),y.push(Q.customFragmentShaderID)),Q.defines!==void 0)for(const I in Q.defines)y.push(I),y.push(Q.defines[I]);return Q.isRawShaderMaterial===!1&&(m(y,Q),c(y,Q),y.push(s.outputColorSpace)),y.push(Q.customProgramCacheKey),y.join()}function m(Q,y){Q.push(y.precision),Q.push(y.outputColorSpace),Q.push(y.envMapMode),Q.push(y.envMapPMREM),Q.push(y.envMapMaxLod),Q.push(y.envMapSize),Q.push(y.mapUv),Q.push(y.alphaMapUv),Q.push(y.lightMapUv),Q.push(y.aoMapUv),Q.push(y.bumpMapUv),Q.push(y.normalMapUv),Q.push(y.displacementMapUv),Q.push(y.emissiveMapUv),Q.push(y.metalnessMapUv),Q.push(y.roughnessMapUv),Q.push(y.anisotropyMapUv),Q.push(y.clearcoatMapUv),Q.push(y.clearcoatNormalMapUv),Q.push(y.clearcoatRoughnessMapUv),Q.push(y.diffuseRoughnessMapUv),Q.push(y.iridescenceMapUv),Q.push(y.iridescenceThicknessMapUv),Q.push(y.sheenColorMapUv),Q.push(y.sheenRoughnessMapUv),Q.push(y.specularMapUv),Q.push(y.specularColorMapUv),Q.push(y.specularIntensityMapUv),Q.push(y.transmissionMapUv),Q.push(y.thicknessMapUv),Q.push(y.combine),Q.push(y.fogExp2),Q.push(y.sizeAttenuation),Q.push(y.morphTargetsCount),Q.push(y.numSunLights),Q.push(y.numDirLights),Q.push(y.numPointLights),Q.push(y.numSpotLights),Q.push(y.numSpotLightMaps),Q.push(y.numHemiLights),Q.push(y.numRectAreaLights),Q.push(y.numSunLightShadows),Q.push(y.numDirLightShadows),Q.push(y.numPointLightShadows),Q.push(y.numSpotLightShadows),Q.push(y.numSpotLightShadowsWithMaps),Q.push(y.numLightProbes),Q.push(y.numLightProbeGrids),Q.push(y.shadowMapType),Q.push(y.toneMapping),Q.push(y.numClippingPlanes),Q.push(y.numClipIntersection),Q.push(y.depthPacking)}function c(Q,y){o.disableAll(),y.instancing&&o.enable(0),y.instancingColor&&o.enable(1),y.instancingMorph&&o.enable(2),y.matcap&&o.enable(3),y.envMap&&o.enable(4),y.normalMapObjectSpace&&o.enable(5),y.normalMapTangentSpace&&o.enable(6),y.clearcoat&&o.enable(7),y.iridescence&&o.enable(8),y.alphaTest&&o.enable(9),y.vertexColors&&o.enable(10),y.vertexAlphas&&o.enable(11),y.vertexUv1s&&o.enable(12),y.vertexUv2s&&o.enable(13),y.vertexUv3s&&o.enable(14),y.vertexTangents&&o.enable(15),y.anisotropy&&o.enable(16),y.alphaHash&&o.enable(17),y.batching&&o.enable(18),y.dispersion&&o.enable(19),y.retroreflection&&o.enable(24),y.diffuseRoughness&&o.enable(25),y.batchingColor&&o.enable(20),y.gradientMap&&o.enable(21),y.packedNormalMap&&o.enable(22),y.vertexNormals&&o.enable(23),Q.push(o.mask),o.disableAll(),y.fog&&o.enable(0),y.useFog&&o.enable(1),y.flatShading&&o.enable(2),y.logarithmicDepthBuffer&&o.enable(3),y.reversedDepthBuffer&&o.enable(4),y.skinning&&o.enable(5),y.morphTargets&&o.enable(6),y.morphNormals&&o.enable(7),y.morphColors&&o.enable(8),y.premultipliedAlpha&&o.enable(9),y.shadowMapEnabled&&o.enable(10),y.doubleSided&&o.enable(11),y.flipSided&&o.enable(12),y.useDepthPacking&&o.enable(13),y.dithering&&o.enable(14),y.transmission&&o.enable(15),y.sheen&&o.enable(16),y.opaque&&o.enable(17),y.pointsUvs&&o.enable(18),y.decodeVideoTexture&&o.enable(19),y.decodeVideoTextureEmissive&&o.enable(20),y.alphaToCoverage&&o.enable(21),y.numLightProbeGrids>0&&o.enable(22),y.hasPositionAttribute&&o.enable(23),Q.push(o.mask)}function M(Q){const y=u[Q.type];let I;if(y){const R=fn[y];I=Go.clone(R.uniforms)}else I=Q.uniforms;return I}function S(Q,y){let I=p.get(y);return I!==void 0?++I.usedTimes:(I=new T5(s,y,Q,a),d.push(I),p.set(y,I)),I}function E(Q){if(--Q.usedTimes===0){const y=d.indexOf(Q);d[y]=d[d.length-1],d.pop(),p.delete(Q.cacheKey),Q.destroy()}}function A(Q){l.remove(Q)}function k(){l.dispose()}return{getParameters:x,getProgramCacheKey:w,getUniforms:M,acquireProgram:S,releaseProgram:E,releaseShaderCache:A,programs:d,dispose:k}}function w5(){let s=new WeakMap;function t(o){return s.has(o)}function e(o){let l=s.get(o);return l===void 0&&(l={},s.set(o,l)),l}function i(o){s.delete(o)}function a(o,l,h){s.get(o)[l]=h}function r(){s=new WeakMap}return{has:t,get:e,remove:i,update:a,dispose:r}}function y5(s,t){return s.groupOrder!==t.groupOrder?s.groupOrder-t.groupOrder:s.renderOrder!==t.renderOrder?s.renderOrder-t.renderOrder:s.material.id!==t.material.id?s.material.id-t.material.id:s.materialVariant!==t.materialVariant?s.materialVariant-t.materialVariant:s.z!==t.z?s.z-t.z:s.id-t.id}function or(s,t){return s.groupOrder!==t.groupOrder?s.groupOrder-t.groupOrder:s.renderOrder!==t.renderOrder?s.renderOrder-t.renderOrder:s.z!==t.z?t.z-s.z:s.id-t.id}function lr(){const s=[];let t=0;const e=[],i=[],a=[];function r(){t=0,e.length=0,i.length=0,a.length=0}function o(u){let f=0;return u.isInstancedMesh&&(f+=2),u.isSkinnedMesh&&(f+=1),f}function l(u,f,x,w,m,c){let M=s[t];return M===void 0?(M={id:u.id,object:u,geometry:f,material:x,materialVariant:o(u),groupOrder:w,renderOrder:u.renderOrder,z:m,group:c},s[t]=M):(M.id=u.id,M.object=u,M.geometry=f,M.material=x,M.materialVariant=o(u),M.groupOrder=w,M.renderOrder=u.renderOrder,M.z=m,M.group=c),t++,M}function h(u,f,x,w,m,c,M){M.reversedDepth===!0&&(m=-m);const S=l(u,f,x,w,m,c);x.transmission>0?i.push(S):x.transparent===!0?a.push(S):e.push(S)}function d(u,f,x,w,m,c){const M=l(u,f,x,w,m,c);x.transmission>0?i.unshift(M):x.transparent===!0?a.unshift(M):e.unshift(M)}function p(u,f){e.length>1&&e.sort(u||y5),i.length>1&&i.sort(f||or),a.length>1&&a.sort(f||or)}function T(){for(let u=t,f=s.length;u<f;u++){const x=s[u];if(x.id===null)break;x.id=null,x.object=null,x.geometry=null,x.material=null,x.group=null}}return{opaque:e,transmissive:i,transparent:a,init:r,push:h,unshift:d,finish:T,sort:p}}function M5(){let s=new WeakMap;function t(i,a){const r=s.get(i);let o;return r===void 0?(o=new lr,s.set(i,[o])):a>=r.length?(o=new lr,r.push(o)):o=r[a],o}function e(){s=new WeakMap}return{get:t,dispose:e}}function E5(){const s={};return{get:function(t){if(s[t.id]!==void 0)return s[t.id];let e;switch(t.type){case"SunLight":case"DirectionalLight":e={direction:new N,color:new $t};break;case"SpotLight":e={position:new N,direction:new N,color:new $t,distance:0,coneCos:0,penumbraCos:0,decay:0};break;case"PointLight":e={position:new N,color:new $t,distance:0,decay:0};break;case"HemisphereLight":e={direction:new N,skyColor:new $t,groundColor:new $t};break;case"RectAreaLight":e={color:new $t,position:new N,halfWidth:new N,halfHeight:new N};break}return s[t.id]=e,e}}}function b5(){const s={};return{get:function(t){if(s[t.id]!==void 0)return s[t.id];let e;switch(t.type){case"SunLight":case"DirectionalLight":e={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new Wt};break;case"SpotLight":e={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new Wt};break;case"PointLight":e={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new Wt,shadowCameraNear:1,shadowCameraFar:1e3};break}return s[t.id]=e,e}}}let k5=0;function S5(s,t){return(t.castShadow?2:0)-(s.castShadow?2:0)+(t.map?1:0)-(s.map?1:0)}function A5(s){const t=new E5,e=b5(),i={version:0,hash:{sunLength:-1,directionalLength:-1,pointLength:-1,spotLength:-1,rectAreaLength:-1,hemiLength:-1,numSunShadows:-1,numDirectionalShadows:-1,numPointShadows:-1,numSpotShadows:-1,numSpotMaps:-1,numLightProbes:-1},ambient:[0,0,0],probe:[],sun:[],sunShadow:[],sunShadowMap:[],sunShadowMatrix:[],sunShadowCascade:[],directional:[],directionalShadow:[],directionalShadowMap:[],directionalShadowMatrix:[],spot:[],spotLightMap:[],spotShadow:[],spotShadowMap:[],spotLightMatrix:[],rectArea:[],rectAreaLTC1:null,rectAreaLTC2:null,point:[],pointShadow:[],pointShadowMap:[],pointShadowMatrix:[],hemi:[],numSpotLightShadowsWithMaps:0,numLightProbes:0};for(let d=0;d<9;d++)i.probe.push(new N);const a=new N,r=new pe,o=new pe;function l(d){let p=0,T=0,u=0;for(let P=0;P<9;P++)i.probe[P].set(0,0,0);let f=0,x=0,w=0,m=0,c=0,M=0,S=0,E=0,A=0,k=0,Q=0,y=0,I=0,R=0;d.sort(S5);for(let P=0,z=d.length;P<z;P++){const L=d[P],G=L.color,q=L.intensity,O=L.distance;let rt=null;if(L.shadow&&L.shadow.map&&(L.shadow.map.texture.format===oi?rt=L.shadow.map.texture:rt=L.shadow.map.depthTexture||L.shadow.map.texture),L.isAmbientLight)p+=G.r*q,T+=G.g*q,u+=G.b*q;else if(L.isLightProbe){for(let W=0;W<9;W++)i.probe[W].addScaledVector(L.sh.coefficients[W],q);R++}else if(L.isSunLight){const W=t.get(L);if(W.color.copy(L.color).multiplyScalar(L.intensity),L.castShadow){const X=L.shadow,st=e.get(L);st.shadowIntensity=X.intensity,st.shadowBias=X.bias,st.shadowNormalBias=X.normalBias,st.shadowRadius=X.radius,st.shadowMapSize.copy(X.mapSize).multiply(X.getFrameExtents()),i.sunShadow[x]=st,i.sunShadowMap[x]=rt;const Mt=X.getViewportCount();for(let Dt=0;Dt<Mt;Dt++)i.sunShadowMatrix[w+Dt]=X.getMatrix(Dt),i.sunShadowCascade[w+Dt]=X._cascadeData[Dt];w+=Mt,x++}i.sun[f]=W,f++}else if(L.isDirectionalLight){const W=t.get(L);if(W.color.copy(L.color).multiplyScalar(L.intensity),L.castShadow){const X=L.shadow,st=e.get(L);st.shadowIntensity=X.intensity,st.shadowBias=X.bias,st.shadowNormalBias=X.normalBias,st.shadowRadius=X.radius,st.shadowMapSize=X.mapSize,i.directionalShadow[m]=st,i.directionalShadowMap[m]=rt,i.directionalShadowMatrix[m]=L.shadow.matrix,A++}i.directional[m]=W,m++}else if(L.isSpotLight){const W=t.get(L);W.position.setFromMatrixPosition(L.matrixWorld),W.color.copy(G).multiplyScalar(q),W.distance=O,W.coneCos=Math.cos(L.angle),W.penumbraCos=Math.cos(L.angle*(1-L.penumbra)),W.decay=L.decay,i.spot[M]=W;const X=L.shadow;if(L.map&&(i.spotLightMap[y]=L.map,y++,X.updateMatrices(L),L.castShadow&&I++),i.spotLightMatrix[M]=X.matrix,L.castShadow){const st=e.get(L);st.shadowIntensity=X.intensity,st.shadowBias=X.bias,st.shadowNormalBias=X.normalBias,st.shadowRadius=X.radius,st.shadowMapSize=X.mapSize,i.spotShadow[M]=st,i.spotShadowMap[M]=rt,Q++}M++}else if(L.isRectAreaLight){const W=t.get(L);W.color.copy(G).multiplyScalar(q),W.halfWidth.set(L.width*.5,0,0),W.halfHeight.set(0,L.height*.5,0),i.rectArea[S]=W,S++}else if(L.isPointLight){const W=t.get(L);if(W.color.copy(L.color).multiplyScalar(L.intensity),W.distance=L.distance,W.decay=L.decay,L.castShadow){const X=L.shadow,st=e.get(L);st.shadowIntensity=X.intensity,st.shadowBias=X.bias,st.shadowNormalBias=X.normalBias,st.shadowRadius=X.radius,st.shadowMapSize=X.mapSize,st.shadowCameraNear=X.camera.near,st.shadowCameraFar=X.camera.far,i.pointShadow[c]=st,i.pointShadowMap[c]=rt,i.pointShadowMatrix[c]=L.shadow.matrix,k++}i.point[c]=W,c++}else if(L.isHemisphereLight){const W=t.get(L);W.skyColor.copy(L.color).multiplyScalar(q),W.groundColor.copy(L.groundColor).multiplyScalar(q),i.hemi[E]=W,E++}}S>0&&(s.has("OES_texture_float_linear")===!0?(i.rectAreaLTC1=wt.LTC_FLOAT_1,i.rectAreaLTC2=wt.LTC_FLOAT_2):(i.rectAreaLTC1=wt.LTC_HALF_1,i.rectAreaLTC2=wt.LTC_HALF_2)),i.ambient[0]=p,i.ambient[1]=T,i.ambient[2]=u;const H=i.hash;(H.sunLength!==f||H.directionalLength!==m||H.pointLength!==c||H.spotLength!==M||H.rectAreaLength!==S||H.hemiLength!==E||H.numSunShadows!==x||H.numDirectionalShadows!==A||H.numPointShadows!==k||H.numSpotShadows!==Q||H.numSpotMaps!==y||H.numLightProbes!==R)&&(i.sun.length=f,i.directional.length=m,i.spot.length=M,i.rectArea.length=S,i.point.length=c,i.hemi.length=E,i.sunShadow.length=x,i.sunShadowMap.length=x,i.sunShadowMatrix.length=w,i.sunShadowCascade.length=w,i.directionalShadow.length=A,i.directionalShadowMap.length=A,i.directionalShadowMatrix.length=A,i.pointShadow.length=k,i.pointShadowMap.length=k,i.pointShadowMatrix.length=k,i.spotShadow.length=Q,i.spotShadowMap.length=Q,i.spotLightMatrix.length=Q+y-I,i.spotLightMap.length=y,i.numSpotLightShadowsWithMaps=I,i.numLightProbes=R,H.sunLength=f,H.directionalLength=m,H.pointLength=c,H.spotLength=M,H.rectAreaLength=S,H.hemiLength=E,H.numSunShadows=x,H.numDirectionalShadows=A,H.numPointShadows=k,H.numSpotShadows=Q,H.numSpotMaps=y,H.numLightProbes=R,i.version=k5++)}function h(d,p){let T=0,u=0,f=0,x=0,w=0,m=0;const c=p.matrixWorldInverse;for(let M=0,S=d.length;M<S;M++){const E=d[M];if(E.isSunLight){const A=i.sun[T];A.direction.setFromMatrixPosition(E.matrixWorld),A.direction.transformDirection(c),T++}else if(E.isDirectionalLight){const A=i.directional[u];A.direction.setFromMatrixPosition(E.matrixWorld),a.setFromMatrixPosition(E.target.matrixWorld),A.direction.sub(a),A.direction.transformDirection(c),u++}else if(E.isSpotLight){const A=i.spot[x];A.position.setFromMatrixPosition(E.matrixWorld),A.position.applyMatrix4(c),A.direction.setFromMatrixPosition(E.matrixWorld),a.setFromMatrixPosition(E.target.matrixWorld),A.direction.sub(a),A.direction.transformDirection(c),x++}else if(E.isRectAreaLight){const A=i.rectArea[w];A.position.setFromMatrixPosition(E.matrixWorld),A.position.applyMatrix4(c),o.identity(),r.copy(E.matrixWorld),r.premultiply(c),o.extractRotation(r),A.halfWidth.set(E.width*.5,0,0),A.halfHeight.set(0,E.height*.5,0),A.halfWidth.applyMatrix4(o),A.halfHeight.applyMatrix4(o),w++}else if(E.isPointLight){const A=i.point[f];A.position.setFromMatrixPosition(E.matrixWorld),A.position.applyMatrix4(c),f++}else if(E.isHemisphereLight){const A=i.hemi[m];A.direction.setFromMatrixPosition(E.matrixWorld),A.direction.transformDirection(c),m++}}}return{setup:l,setupView:h,state:i}}function dr(s){const t=new A5(s),e=[],i=[],a=[];function r(T){p.camera=T,e.length=0,i.length=0,a.length=0}function o(T){T.isLightProbeGrid?a.push(T):e.push(T)}function l(T){i.push(T)}function h(){t.setup(e),a.sort((T,u)=>T.priority-u.priority||T.id-u.id)}function d(T){t.setupView(e,T)}const p={lightsArray:e,shadowsArray:i,lightProbeGridArray:a,camera:null,lights:t,transmissionRenderTarget:{},textureUnits:0};return{init:r,state:p,setupLights:h,setupLightsView:d,pushLight:o,pushShadow:l}}function C5(s){let t=new WeakMap;function e(a,r=0){const o=t.get(a);let l;return o===void 0?(l=new dr(s),t.set(a,[l])):r>=o.length?(l=new dr(s),o.push(l)):l=o[r],l}function i(){t=new WeakMap}return{get:e,dispose:i}}const L5=`void main() {
	gl_Position = vec4( position, 1.0 );
}`,R5=`uniform sampler2D shadow_pass;
uniform vec2 resolution;
uniform float radius;
void main() {
	const float samples = float( VSM_SAMPLES );
	float mean = 0.0;
	float squared_mean = 0.0;
	float uvStride = samples <= 1.0 ? 0.0 : 2.0 / ( samples - 1.0 );
	float uvStart = samples <= 1.0 ? 0.0 : - 1.0;
	for ( float i = 0.0; i < samples; i ++ ) {
		float uvOffset = uvStart + i * uvStride;
		#ifdef HORIZONTAL_PASS
			vec2 distribution = texture2D( shadow_pass, ( gl_FragCoord.xy + vec2( uvOffset, 0.0 ) * radius ) / resolution ).rg;
			mean += distribution.x;
			squared_mean += distribution.y * distribution.y + distribution.x * distribution.x;
		#else
			float depth = texture2D( shadow_pass, ( gl_FragCoord.xy + vec2( 0.0, uvOffset ) * radius ) / resolution ).r;
			mean += depth;
			squared_mean += depth * depth;
		#endif
	}
	mean = mean / samples;
	squared_mean = squared_mean / samples;
	float std_dev = sqrt( max( 0.0, squared_mean - mean * mean ) );
	gl_FragColor = vec4( mean, std_dev, 0.0, 1.0 );
}`,D5=[new N(1,0,0),new N(-1,0,0),new N(0,1,0),new N(0,-1,0),new N(0,0,1),new N(0,0,-1)],H5=[new N(0,-1,0),new N(0,-1,0),new N(0,0,1),new N(0,0,-1),new N(0,-1,0),new N(0,-1,0)],hr=new pe,ji=new N,Xa=new N;function F5(s,t,e){let i=new is;const a=new Wt,r=new Wt,o=new Qe,l=new qo,h=new jo,d={},p=e.maxTextureSize,T={[Yn]:Ge,[Ge]:Yn,[An]:An},u=new li({defines:{VSM_SAMPLES:8},uniforms:{shadow_pass:{value:null},resolution:{value:new Wt},radius:{value:4}},vertexShader:L5,fragmentShader:R5}),f=u.clone();f.defines.HORIZONTAL_PASS=1;const x=new Ze;x.setAttribute("position",new _n(new Float32Array([-1,-1,.5,3,-1,.5,-1,3,.5]),3));const w=new dn(x,u),m=this;this.enabled=!1,this.autoUpdate=!0,this.needsUpdate=!1,this.type=Ns;let c=this.type;this.render=function(k,Q,y){if(m.enabled===!1||m.autoUpdate===!1&&m.needsUpdate===!1||k.length===0)return;this.type===H3&&(Ut("WebGLShadowMap: PCFSoftShadowMap has been removed. Using PCFShadowMap instead."),this.type=Ns);const I=s.getRenderTarget(),R=s.getActiveCubeFace(),H=s.getActiveMipmapLevel(),P=s.state;P.setBlending(Li),P.buffers.depth.getReversed()===!0?P.buffers.color.setClear(0,0,0,0):P.buffers.color.setClear(1,1,1,1),P.buffers.depth.setTest(!0),P.setScissorTest(!1);const z=c!==this.type;z&&Q.traverse(function(L){L.material&&(Array.isArray(L.material)?L.material.forEach(G=>G.needsUpdate=!0):L.material.needsUpdate=!0)});for(let L=0,G=k.length;L<G;L++){const q=k[L],O=q.shadow;if(O===void 0){Ut("WebGLShadowMap:",q,"has no shadow.");continue}if(O.autoUpdate===!1&&O.needsUpdate===!1)continue;a.copy(O.mapSize);const rt=O.getFrameExtents();a.multiply(rt),r.copy(O.mapSize),(a.x>p||a.y>p)&&(a.x>p&&(r.x=Math.floor(p/rt.x),a.x=r.x*rt.x,O.mapSize.x=r.x),a.y>p&&(r.y=Math.floor(p/rt.y),a.y=r.y*rt.y,O.mapSize.y=r.y));const W=s.state.buffers.depth.getReversed();if(O.camera._reversedDepth=W,O.map===null||z===!0){if(O.map!==null&&(O.map.depthTexture!==null&&(O.map.depthTexture.dispose(),O.map.depthTexture=null),O.map.dispose()),this.type===Yi){if(q.isPointLight){Ut("WebGLShadowMap: VSM shadow maps are not supported for PointLights. Use PCF or BasicShadowMap instead.");continue}O.map=new xn(a.x,a.y,{format:oi,type:wn,minFilter:ze,magFilter:ze,generateMipmaps:!1}),O.map.texture.name=q.name+".shadowMap",O.map.depthTexture=new Pi(a.x,a.y,Qn),O.map.depthTexture.name=q.name+".shadowMapDepth",O.map.depthTexture.format=Jn,O.map.depthTexture.compareFunction=null,O.map.depthTexture.minFilter=Re,O.map.depthTexture.magFilter=Re}else q.isPointLight?(O.map=new X2(a.x),O.map.depthTexture=new jr(a.x,vn)):(O.map=new xn(a.x,a.y),O.map.depthTexture=new Pi(a.x,a.y,vn)),O.map.depthTexture.name=q.name+".shadowMap",O.map.depthTexture.format=Jn,this.type===Ns?(O.map.depthTexture.compareFunction=W?Dr:Rr,O.map.depthTexture.minFilter=ze,O.map.depthTexture.magFilter=ze):(O.map.depthTexture.compareFunction=null,O.map.depthTexture.minFilter=Re,O.map.depthTexture.magFilter=Re);O.camera.updateProjectionMatrix()}O.map.isWebGLCubeRenderTarget!==!0&&(O.map.width!==a.x||O.map.height!==a.y)&&O.map.setSize(a.x,a.y);const X=O.map.isWebGLCubeRenderTarget?6:O.getViewportCount();q.isPointLight!==!0&&O.updateMatrices(q,y);const st=O.camera.layers.mask&4294967294?O.camera.layers:y.layers;for(let Mt=0;Mt<X;Mt++){const Dt=O.getCamera(Mt);if(q.isPointLight){const Y=O.camera,xt=O.matrix,Et=q.distance||Y.far;Et!==Y.far&&(Y.far=Et,Y.updateProjectionMatrix()),ji.setFromMatrixPosition(q.matrixWorld),Y.position.copy(ji),Xa.copy(Y.position),Xa.add(D5[Mt]),Y.up.copy(H5[Mt]),Y.lookAt(Xa),Y.updateMatrixWorld(),xt.makeTranslation(-ji.x,-ji.y,-ji.z),hr.multiplyMatrices(Y.projectionMatrix,Y.matrixWorldInverse),O._frustum.setFromProjectionMatrix(hr,Y.coordinateSystem,Y.reversedDepth)}if(O.map.isWebGLCubeRenderTarget)s.setRenderTarget(O.map,Mt),s.clear();else{Mt===0&&(s.setRenderTarget(O.map),s.clear());const Y=O.getViewport(Mt);o.set(r.x*Y.x,r.y*Y.y,r.x*Y.z,r.y*Y.w),P.viewport(o)}i=O.getFrustum(Mt),E(Q,y,Dt,q,st,this.type)}O.isPointLightShadow!==!0&&this.type===Yi&&M(O,y),O.needsUpdate=!1}c=this.type,m.needsUpdate=!1,s.setRenderTarget(I,R,H)};function M(k,Q){const y=t.update(w);u.defines.VSM_SAMPLES!==k.blurSamples&&(u.defines.VSM_SAMPLES=k.blurSamples,f.defines.VSM_SAMPLES=k.blurSamples,u.needsUpdate=!0,f.needsUpdate=!0),k.mapPass===null?k.mapPass=new xn(a.x,a.y,{format:oi,type:wn}):(k.mapPass.width!==k.map.width||k.mapPass.height!==k.map.height)&&k.mapPass.setSize(k.map.width,k.map.height),u.uniforms.shadow_pass.value=k.map.depthTexture,u.uniforms.resolution.value.set(k.map.width,k.map.height),u.uniforms.radius.value=k.radius,s.setRenderTarget(k.mapPass),s.clear(),s.renderBufferDirect(Q,null,y,u,w,null),f.uniforms.shadow_pass.value=k.mapPass.texture,f.uniforms.resolution.value.set(k.map.width,k.map.height),f.uniforms.radius.value=k.radius,s.setRenderTarget(k.map),s.clear(),s.renderBufferDirect(Q,null,y,f,w,null)}function S(k,Q,y,I){let R=null;const H=y.isPointLight===!0?k.customDistanceMaterial:k.customDepthMaterial;if(H!==void 0)R=H;else if(R=y.isPointLight===!0?h:l,s.localClippingEnabled&&Q.clipShadows===!0&&Array.isArray(Q.clippingPlanes)&&Q.clippingPlanes.length!==0||Q.displacementMap&&Q.displacementScale!==0||Q.alphaMap&&Q.alphaTest>0||Q.map&&Q.alphaTest>0||Q.alphaToCoverage===!0){const P=R.uuid,z=Q.uuid;let L=d[P];L===void 0&&(L={},d[P]=L);let G=L[z];G===void 0&&(G=R.clone(),L[z]=G,Q.addEventListener("dispose",A)),R=G}if(R.visible=Q.visible,R.wireframe=Q.wireframe,I===Yi?R.side=Q.shadowSide!==null?Q.shadowSide:Q.side:R.side=Q.shadowSide!==null?Q.shadowSide:T[Q.side],R.alphaMap=Q.alphaMap,R.alphaTest=Q.alphaToCoverage===!0?.5:Q.alphaTest,R.map=Q.map,R.clipShadows=Q.clipShadows,R.clippingPlanes=Q.clippingPlanes,R.clipIntersection=Q.clipIntersection,R.displacementMap=Q.displacementMap,R.displacementScale=Q.displacementScale,R.displacementBias=Q.displacementBias,R.wireframeLinewidth=Q.wireframeLinewidth,R.linewidth=Q.linewidth,y.isPointLight===!0&&R.isMeshDistanceMaterial===!0){const P=s.properties.get(R);P.light=y}return R}function E(k,Q,y,I,R,H){if(k.visible===!1)return;if(k.layers.test(R)&&(k.isMesh||k.isLine||k.isPoints)&&(k.castShadow||k.receiveShadow&&H===Yi)&&(!k.frustumCulled||k.intersectsFrustum(i))){k.modelViewMatrix.multiplyMatrices(y.matrixWorldInverse,k.matrixWorld);const L=t.update(k),G=k.material;if(Array.isArray(G)){const q=L.groups;for(let O=0,rt=q.length;O<rt;O++){const W=q[O],X=G[W.materialIndex];if(X&&X.visible){const st=S(k,X,I,H);k.onBeforeShadow(s,k,Q,y,L,st,W),s.renderBufferDirect(y,null,L,st,k,W),k.onAfterShadow(s,k,Q,y,L,st,W)}}}else if(G.visible){const q=S(k,G,I,H);k.onBeforeShadow(s,k,Q,y,L,q,null),s.renderBufferDirect(y,null,L,q,k,null),k.onAfterShadow(s,k,Q,y,L,q,null)}}const z=k.children;for(let L=0,G=z.length;L<G;L++)E(z[L],Q,y,I,R,H)}function A(k){k.target.removeEventListener("dispose",A);for(const y in d){const I=d[y],R=k.target.uuid;R in I&&(I[R].dispose(),delete I[R])}}}function P5(s,t){function e(){let C=!1;const $=new Qe;let j=null;const ft=new Qe(0,0,0,0);return{setMask:function(ht){j!==ht&&!C&&(s.colorMask(ht,ht,ht,ht),j=ht)},setLocked:function(ht){C=ht},setClear:function(ht,pt,Ht,qt,lt){lt===!0&&(ht*=qt,pt*=qt,Ht*=qt),$.set(ht,pt,Ht,qt),ft.equals($)===!1&&(s.clearColor(ht,pt,Ht,qt),ft.copy($))},reset:function(){C=!1,j=null,ft.set(-1,0,0,0)}}}function i(){let C=!1,$=!1,j=null,ft=null,ht=null;return{setReversed:function(pt){if($!==pt){const Ht=t.get("EXT_clip_control");pt?Ht.clipControlEXT(Ht.LOWER_LEFT_EXT,Ht.ZERO_TO_ONE_EXT):Ht.clipControlEXT(Ht.LOWER_LEFT_EXT,Ht.NEGATIVE_ONE_TO_ONE_EXT),$=pt;const qt=ht;ht=null,this.setClear(qt)}},getReversed:function(){return $},setTest:function(pt){pt?at(s.DEPTH_TEST):bt(s.DEPTH_TEST)},setMask:function(pt){j!==pt&&!C&&(s.depthMask(pt),j=pt)},setFunc:function(pt){if($&&(pt=mo[pt]),ft!==pt){switch(pt){case qa:s.depthFunc(s.NEVER);break;case ja:s.depthFunc(s.ALWAYS);break;case Ya:s.depthFunc(s.LESS);break;case $i:s.depthFunc(s.LEQUAL);break;case Ja:s.depthFunc(s.EQUAL);break;case Ka:s.depthFunc(s.GEQUAL);break;case $a:s.depthFunc(s.GREATER);break;case t2:s.depthFunc(s.NOTEQUAL);break;default:s.depthFunc(s.LEQUAL)}ft=pt}},setLocked:function(pt){C=pt},setClear:function(pt){ht!==pt&&(ht=pt,$&&(pt=1-pt),s.clearDepth(pt))},reset:function(){C=!1,j=null,ft=null,ht=null,$=!1}}}function a(){let C=!1,$=null,j=null,ft=null,ht=null,pt=null,Ht=null,qt=null,lt=null;return{setTest:function(Ft){C||(Ft?at(s.STENCIL_TEST):bt(s.STENCIL_TEST))},setMask:function(Ft){$!==Ft&&!C&&(s.stencilMask(Ft),$=Ft)},setFunc:function(Ft,Xt,vt){(j!==Ft||ft!==Xt||ht!==vt)&&(s.stencilFunc(Ft,Xt,vt),j=Ft,ft=Xt,ht=vt)},setOp:function(Ft,Xt,vt){(pt!==Ft||Ht!==Xt||qt!==vt)&&(s.stencilOp(Ft,Xt,vt),pt=Ft,Ht=Xt,qt=vt)},setLocked:function(Ft){C=Ft},setClear:function(Ft){lt!==Ft&&(s.clearStencil(Ft),lt=Ft)},reset:function(){C=!1,$=null,j=null,ft=null,ht=null,pt=null,Ht=null,qt=null,lt=null}}}const r=new e,o=new i,l=new a;let h={};const d=new WeakMap;let p={},T={},u={},f=new WeakMap,x=[],w=null,m=!1,c=null,M=null,S=null,E=null,A=null,k=null,Q=null,y=new $t(0,0,0),I=0,R=!1,H=null,P=null,z=null,L=null,G=null;const q=s.getParameter(s.MAX_COMBINED_TEXTURE_IMAGE_UNITS);let O=!1,rt=0;const W=s.getParameter(s.VERSION);W.indexOf("WebGL")!==-1?(rt=parseFloat(/^WebGL (\d)/.exec(W)[1]),O=rt>=1):W.indexOf("OpenGL ES")!==-1&&(rt=parseFloat(/^OpenGL ES (\d)/.exec(W)[1]),O=rt>=2);let X=null,st={};const Mt=s.getParameter(s.SCISSOR_BOX),Dt=s.getParameter(s.VIEWPORT),Y=new Qe().fromArray(Mt),xt=new Qe().fromArray(Dt);function Et(C,$,j,ft){const ht=new Uint8Array(4),pt=s.createTexture();s.bindTexture(C,pt),s.texParameteri(C,s.TEXTURE_MIN_FILTER,s.NEAREST),s.texParameteri(C,s.TEXTURE_MAG_FILTER,s.NEAREST);for(let Ht=0;Ht<j;Ht++)C===s.TEXTURE_3D||C===s.TEXTURE_2D_ARRAY?s.texImage3D($,0,s.RGBA,1,1,ft,0,s.RGBA,s.UNSIGNED_BYTE,ht):s.texImage2D($+Ht,0,s.RGBA,1,1,0,s.RGBA,s.UNSIGNED_BYTE,ht);return pt}const it={};it[s.TEXTURE_2D]=Et(s.TEXTURE_2D,s.TEXTURE_2D,1),it[s.TEXTURE_CUBE_MAP]=Et(s.TEXTURE_CUBE_MAP,s.TEXTURE_CUBE_MAP_POSITIVE_X,6),it[s.TEXTURE_2D_ARRAY]=Et(s.TEXTURE_2D_ARRAY,s.TEXTURE_2D_ARRAY,1,1),it[s.TEXTURE_3D]=Et(s.TEXTURE_3D,s.TEXTURE_3D,1,1),r.setClear(0,0,0,1),o.setClear(1),l.setClear(0),at(s.DEPTH_TEST),o.setFunc($i),ge(!1),de(u1),at(s.CULL_FACE),zt(Li);function at(C){p[C]!==!0&&(s.enable(C),p[C]=!0)}function bt(C){p[C]!==!1&&(s.disable(C),p[C]=!1)}function Zt(C,$){return u[C]!==$?(s.bindFramebuffer(C,$),u[C]=$,C===s.DRAW_FRAMEBUFFER&&(u[s.FRAMEBUFFER]=$),C===s.FRAMEBUFFER&&(u[s.DRAW_FRAMEBUFFER]=$),!0):!1}function kt(C,$){let j=x,ft=!1;if(C){j=f.get($),j===void 0&&(j=[],f.set($,j));const ht=C.textures;if(j.length!==ht.length||j[0]!==s.COLOR_ATTACHMENT0){for(let pt=0,Ht=ht.length;pt<Ht;pt++)j[pt]=s.COLOR_ATTACHMENT0+pt;j.length=ht.length,ft=!0}}else j[0]!==s.BACK&&(j[0]=s.BACK,ft=!0);ft&&s.drawBuffers(j)}function Nt(C){return w!==C?(s.useProgram(C),w=C,!0):!1}const Pt={[Ci]:s.FUNC_ADD,[P3]:s.FUNC_SUBTRACT,[I3]:s.FUNC_REVERSE_SUBTRACT};Pt[N3]=s.MIN,Pt[V3]=s.MAX;const Rt={[U3]:s.ZERO,[B3]:s.ONE,[O3]:s.SRC_COLOR,[mr]:s.SRC_ALPHA,[q3]:s.SRC_ALPHA_SATURATE,[W3]:s.DST_COLOR,[G3]:s.DST_ALPHA,[z3]:s.ONE_MINUS_SRC_COLOR,[fr]:s.ONE_MINUS_SRC_ALPHA,[X3]:s.ONE_MINUS_DST_COLOR,[Z3]:s.ONE_MINUS_DST_ALPHA,[j3]:s.CONSTANT_COLOR,[Y3]:s.ONE_MINUS_CONSTANT_COLOR,[J3]:s.CONSTANT_ALPHA,[K3]:s.ONE_MINUS_CONSTANT_ALPHA};function zt(C,$,j,ft,ht,pt,Ht,qt,lt,Ft){if(C===Li){m===!0&&(bt(s.BLEND),m=!1);return}if(m===!1&&(at(s.BLEND),m=!0),C!==F3){if(C!==c||Ft!==R){if((M!==Ci||A!==Ci)&&(s.blendEquation(s.FUNC_ADD),M=Ci,A=Ci),Ft)switch(C){case Ki:s.blendFuncSeparate(s.ONE,s.ONE_MINUS_SRC_ALPHA,s.ONE,s.ONE_MINUS_SRC_ALPHA);break;case p1:s.blendFunc(s.ONE,s.ONE);break;case m1:s.blendFuncSeparate(s.ZERO,s.ONE_MINUS_SRC_COLOR,s.ZERO,s.ONE);break;case f1:s.blendFuncSeparate(s.DST_COLOR,s.ONE_MINUS_SRC_ALPHA,s.ZERO,s.ONE);break;default:ae("WebGLState: Invalid blending: ",C);break}else switch(C){case Ki:s.blendFuncSeparate(s.SRC_ALPHA,s.ONE_MINUS_SRC_ALPHA,s.ONE,s.ONE_MINUS_SRC_ALPHA);break;case p1:s.blendFuncSeparate(s.SRC_ALPHA,s.ONE,s.ONE,s.ONE);break;case m1:ae("WebGLState: SubtractiveBlending requires material.premultipliedAlpha = true");break;case f1:ae("WebGLState: MultiplyBlending requires material.premultipliedAlpha = true");break;default:ae("WebGLState: Invalid blending: ",C);break}S=null,E=null,k=null,Q=null,y.set(0,0,0),I=0,c=C,R=Ft}return}ht=ht||$,pt=pt||j,Ht=Ht||ft,($!==M||ht!==A)&&(s.blendEquationSeparate(Pt[$],Pt[ht]),M=$,A=ht),(j!==S||ft!==E||pt!==k||Ht!==Q)&&(s.blendFuncSeparate(Rt[j],Rt[ft],Rt[pt],Rt[Ht]),S=j,E=ft,k=pt,Q=Ht),(qt.equals(y)===!1||lt!==I)&&(s.blendColor(qt.r,qt.g,qt.b,lt),y.copy(qt),I=lt),c=C,R=!1}function ie(C,$){C.side===An?bt(s.CULL_FACE):at(s.CULL_FACE);let j=C.side===Ge;$&&(j=!j),ge(j),C.blending===Ki&&C.transparent===!1?zt(Li):zt(C.blending,C.blendEquation,C.blendSrc,C.blendDst,C.blendEquationAlpha,C.blendSrcAlpha,C.blendDstAlpha,C.blendColor,C.blendAlpha,C.premultipliedAlpha),o.setFunc(C.depthFunc),o.setTest(C.depthTest),o.setMask(C.depthWrite),r.setMask(C.colorWrite);const ft=C.stencilWrite;l.setTest(ft),ft&&(l.setMask(C.stencilWriteMask),l.setFunc(C.stencilFunc,C.stencilRef,C.stencilFuncMask),l.setOp(C.stencilFail,C.stencilZFail,C.stencilZPass)),Ee(C.polygonOffset,C.polygonOffsetFactor,C.polygonOffsetUnits),C.alphaToCoverage===!0?at(s.SAMPLE_ALPHA_TO_COVERAGE):bt(s.SAMPLE_ALPHA_TO_COVERAGE)}function ge(C){H!==C&&(C?s.frontFace(s.CW):s.frontFace(s.CCW),H=C)}function de(C){C!==R3?(at(s.CULL_FACE),C!==P&&(C===u1?s.cullFace(s.BACK):C===D3?s.cullFace(s.FRONT):s.cullFace(s.FRONT_AND_BACK))):bt(s.CULL_FACE),P=C}function cn(C){C!==z&&(O&&s.lineWidth(C),z=C)}function Ee(C,$,j){C?(at(s.POLYGON_OFFSET_FILL),(L!==$||G!==j)&&(L=$,G=j,o.getReversed()&&($=-$,j=-j),s.polygonOffset($,j))):bt(s.POLYGON_OFFSET_FILL)}function je(C){C?at(s.SCISSOR_TEST):bt(s.SCISSOR_TEST)}function Ye(C){C===void 0&&(C=s.TEXTURE0+q-1),X!==C&&(s.activeTexture(C),X=C)}function Je(C,$,j){j===void 0&&(X===null?j=s.TEXTURE0+q-1:j=X);let ft=st[j];ft===void 0&&(ft={type:void 0,texture:void 0},st[j]=ft),(ft.type!==C||ft.texture!==$)&&(X!==j&&(s.activeTexture(j),X=j),s.bindTexture(C,$||it[C]),ft.type=C,ft.texture=$)}function F(){const C=st[X];C!==void 0&&C.type!==void 0&&(s.bindTexture(C.type,null),C.type=void 0,C.texture=void 0)}function Ke(){try{s.compressedTexImage2D(...arguments)}catch(C){ae("WebGLState:",C)}}function me(){try{s.compressedTexImage3D(...arguments)}catch(C){ae("WebGLState:",C)}}function fe(){try{s.texSubImage2D(...arguments)}catch(C){ae("WebGLState:",C)}}function _t(){try{s.texSubImage3D(...arguments)}catch(C){ae("WebGLState:",C)}}function we(){try{s.compressedTexSubImage2D(...arguments)}catch(C){ae("WebGLState:",C)}}function It(){try{s.compressedTexSubImage3D(...arguments)}catch(C){ae("WebGLState:",C)}}function Bt(){try{s.texStorage2D(...arguments)}catch(C){ae("WebGLState:",C)}}function b(){try{s.texStorage3D(...arguments)}catch(C){ae("WebGLState:",C)}}function g(){try{s.texImage2D(...arguments)}catch(C){ae("WebGLState:",C)}}function U(){try{s.texImage3D(...arguments)}catch(C){ae("WebGLState:",C)}}function ot(C){return T[C]!==void 0?T[C]:s.getParameter(C)}function tt(C,$){T[C]!==$&&(s.pixelStorei(C,$),T[C]=$)}function ut(C){Y.equals(C)===!1&&(s.scissor(C.x,C.y,C.z,C.w),Y.copy(C))}function Qt(C){xt.equals(C)===!1&&(s.viewport(C.x,C.y,C.z,C.w),xt.copy(C))}function J(C,$){let j=d.get($);j===void 0&&(j=new WeakMap,d.set($,j));let ft=j.get(C);ft===void 0&&(ft=s.getUniformBlockIndex($,C.name),s.uniformBlockBinding($,ft,ft),j.set(C,ft))}function K(C,$,j){const ht=d.get($).get(C);h[ht]!==j&&(s.bindBufferBase(s.UNIFORM_BUFFER,ht,j),h[ht]=j)}function mt(){s.disable(s.BLEND),s.disable(s.CULL_FACE),s.disable(s.DEPTH_TEST),s.disable(s.POLYGON_OFFSET_FILL),s.disable(s.SCISSOR_TEST),s.disable(s.STENCIL_TEST),s.disable(s.SAMPLE_ALPHA_TO_COVERAGE),s.blendEquation(s.FUNC_ADD),s.blendFunc(s.ONE,s.ZERO),s.blendFuncSeparate(s.ONE,s.ZERO,s.ONE,s.ZERO),s.blendColor(0,0,0,0),s.colorMask(!0,!0,!0,!0),s.clearColor(0,0,0,0),s.depthMask(!0),s.depthFunc(s.LESS),o.setReversed(!1),s.clearDepth(1),s.stencilMask(4294967295),s.stencilFunc(s.ALWAYS,0,4294967295),s.stencilOp(s.KEEP,s.KEEP,s.KEEP),s.clearStencil(0),s.cullFace(s.BACK),s.frontFace(s.CCW),s.polygonOffset(0,0),s.activeTexture(s.TEXTURE0),s.bindFramebuffer(s.FRAMEBUFFER,null),s.bindFramebuffer(s.DRAW_FRAMEBUFFER,null),s.bindFramebuffer(s.READ_FRAMEBUFFER,null),s.useProgram(null),s.lineWidth(1),s.scissor(0,0,s.canvas.width,s.canvas.height),s.viewport(0,0,s.canvas.width,s.canvas.height),s.pixelStorei(s.PACK_ALIGNMENT,4),s.pixelStorei(s.UNPACK_ALIGNMENT,4),s.pixelStorei(s.UNPACK_FLIP_Y_WEBGL,!1),s.pixelStorei(s.UNPACK_PREMULTIPLY_ALPHA_WEBGL,!1),s.pixelStorei(s.UNPACK_COLORSPACE_CONVERSION_WEBGL,s.BROWSER_DEFAULT_WEBGL),s.pixelStorei(s.PACK_ROW_LENGTH,0),s.pixelStorei(s.PACK_SKIP_PIXELS,0),s.pixelStorei(s.PACK_SKIP_ROWS,0),s.pixelStorei(s.UNPACK_ROW_LENGTH,0),s.pixelStorei(s.UNPACK_IMAGE_HEIGHT,0),s.pixelStorei(s.UNPACK_SKIP_PIXELS,0),s.pixelStorei(s.UNPACK_SKIP_ROWS,0),s.pixelStorei(s.UNPACK_SKIP_IMAGES,0),p={},T={},X=null,st={},u={},h={},f=new WeakMap,x=[],w=null,m=!1,c=null,M=null,S=null,E=null,A=null,k=null,Q=null,y=new $t(0,0,0),I=0,R=!1,H=null,P=null,z=null,L=null,G=null,Y.set(0,0,s.canvas.width,s.canvas.height),xt.set(0,0,s.canvas.width,s.canvas.height),r.reset(),o.reset(),l.reset()}return{buffers:{color:r,depth:o,stencil:l},enable:at,disable:bt,bindFramebuffer:Zt,drawBuffers:kt,useProgram:Nt,setBlending:zt,setMaterial:ie,setFlipSided:ge,setCullFace:de,setLineWidth:cn,setPolygonOffset:Ee,setScissorTest:je,activeTexture:Ye,bindTexture:Je,unbindTexture:F,compressedTexImage2D:Ke,compressedTexImage3D:me,texImage2D:g,texImage3D:U,pixelStorei:tt,getParameter:ot,updateUBOMapping:J,uniformBlockBinding:K,texStorage2D:Bt,texStorage3D:b,texSubImage2D:fe,texSubImage3D:_t,compressedTexSubImage2D:we,compressedTexSubImage3D:It,scissor:ut,viewport:Qt,reset:mt}}function I5(s,t,e,i,a,r,o){const l=t.has("WEBGL_multisampled_render_to_texture")?t.get("WEBGL_multisampled_render_to_texture"):null,h=typeof navigator>"u"?!1:/OculusBrowser/g.test(navigator.userAgent),d=new Wt,p=new WeakMap,T=new Set;let u;const f=new WeakMap,x=new Set,w=new FinalizationRegistry(b=>x.delete(b));let m=!1;try{m=typeof OffscreenCanvas<"u"&&new OffscreenCanvas(1,1).getContext("2d")!==null}catch{}function c(b,g){return m?new OffscreenCanvas(b,g):Ys("canvas")}function M(b,g,U){let ot=1;const tt=Bt(b);if((tt.width>U||tt.height>U)&&(ot=U/Math.max(tt.width,tt.height)),ot<1)if(typeof HTMLImageElement<"u"&&b instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&b instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&b instanceof ImageBitmap||typeof VideoFrame<"u"&&b instanceof VideoFrame){const ut=Math.floor(ot*tt.width),Qt=Math.floor(ot*tt.height);u===void 0&&(u=c(ut,Qt));const J=g?c(ut,Qt):u;return J.width=ut,J.height=Qt,J.getContext("2d").drawImage(b,0,0,ut,Qt),Ut("WebGLRenderer: Texture has been resized from ("+tt.width+"x"+tt.height+") to ("+ut+"x"+Qt+")."),J}else return"data"in b&&Ut("WebGLRenderer: Image in DataTexture is too big ("+tt.width+"x"+tt.height+")."),b;return b}function S(b){return b.generateMipmaps}function E(b){s.generateMipmap(b)}function A(b){return b.isWebGLCubeRenderTarget?s.TEXTURE_CUBE_MAP:b.isWebGL3DRenderTarget?s.TEXTURE_3D:b.isWebGLArrayRenderTarget||b.isCompressedArrayTexture?s.TEXTURE_2D_ARRAY:s.TEXTURE_2D}function k(b,g,U,ot,tt,ut=!1){if(b!==null){if(s[b]!==void 0)return s[b];Ut("WebGLRenderer: Attempt to use non-existing WebGL internal format '"+b+"'")}let Qt;ot&&(Qt=t.get("EXT_texture_norm16"),Qt||Ut("WebGLRenderer: Unable to use normalized textures without EXT_texture_norm16 extension"));let J=g;if(g===s.RED&&(U===s.FLOAT&&(J=s.R32F),U===s.HALF_FLOAT&&(J=s.R16F),U===s.UNSIGNED_BYTE&&(J=s.R8),U===s.UNSIGNED_SHORT&&Qt&&(J=Qt.R16_EXT),U===s.SHORT&&Qt&&(J=Qt.R16_SNORM_EXT)),g===s.RED_INTEGER&&(U===s.UNSIGNED_BYTE&&(J=s.R8UI),U===s.UNSIGNED_SHORT&&(J=s.R16UI),U===s.UNSIGNED_INT&&(J=s.R32UI),U===s.BYTE&&(J=s.R8I),U===s.SHORT&&(J=s.R16I),U===s.INT&&(J=s.R32I)),g===s.RG&&(U===s.FLOAT&&(J=s.RG32F),U===s.HALF_FLOAT&&(J=s.RG16F),U===s.UNSIGNED_BYTE&&(J=s.RG8),U===s.UNSIGNED_SHORT&&Qt&&(J=Qt.RG16_EXT),U===s.SHORT&&Qt&&(J=Qt.RG16_SNORM_EXT)),g===s.RG_INTEGER&&(U===s.UNSIGNED_BYTE&&(J=s.RG8UI),U===s.UNSIGNED_SHORT&&(J=s.RG16UI),U===s.UNSIGNED_INT&&(J=s.RG32UI),U===s.BYTE&&(J=s.RG8I),U===s.SHORT&&(J=s.RG16I),U===s.INT&&(J=s.RG32I)),g===s.RGB_INTEGER&&(U===s.UNSIGNED_BYTE&&(J=s.RGB8UI),U===s.UNSIGNED_SHORT&&(J=s.RGB16UI),U===s.UNSIGNED_INT&&(J=s.RGB32UI),U===s.BYTE&&(J=s.RGB8I),U===s.SHORT&&(J=s.RGB16I),U===s.INT&&(J=s.RGB32I)),g===s.RGBA_INTEGER&&(U===s.UNSIGNED_BYTE&&(J=s.RGBA8UI),U===s.UNSIGNED_SHORT&&(J=s.RGBA16UI),U===s.UNSIGNED_INT&&(J=s.RGBA32UI),U===s.BYTE&&(J=s.RGBA8I),U===s.SHORT&&(J=s.RGBA16I),U===s.INT&&(J=s.RGBA32I)),g===s.RGB&&(U===s.UNSIGNED_SHORT&&Qt&&(J=Qt.RGB16_EXT),U===s.SHORT&&Qt&&(J=Qt.RGB16_SNORM_EXT),U===s.UNSIGNED_INT_5_9_9_9_REV&&(J=s.RGB9_E5),U===s.UNSIGNED_INT_10F_11F_11F_REV&&(J=s.R11F_G11F_B10F)),g===s.RGBA){const K=ut?js:ee.getTransfer(tt);U===s.FLOAT&&(J=s.RGBA32F),U===s.HALF_FLOAT&&(J=s.RGBA16F),U===s.UNSIGNED_BYTE&&(J=K===le?s.SRGB8_ALPHA8:s.RGBA8),U===s.UNSIGNED_SHORT&&Qt&&(J=Qt.RGBA16_EXT),U===s.SHORT&&Qt&&(J=Qt.RGBA16_SNORM_EXT),U===s.UNSIGNED_SHORT_4_4_4_4&&(J=s.RGBA4),U===s.UNSIGNED_SHORT_5_5_5_1&&(J=s.RGB5_A1)}return(J===s.R16F||J===s.R32F||J===s.RG16F||J===s.RG32F||J===s.RGBA16F||J===s.RGBA32F)&&t.get("EXT_color_buffer_float"),J}function Q(b,g){let U;return b?g===null||g===vn||g===Fi?U=s.DEPTH24_STENCIL8:g===Qn?U=s.DEPTH32F_STENCIL8:g===es&&(U=s.DEPTH24_STENCIL8,Ut("DepthTexture: 16 bit depth attachment is not supported with stencil. Using 24-bit attachment.")):g===null||g===vn||g===Fi?U=s.DEPTH_COMPONENT24:g===Qn?U=s.DEPTH_COMPONENT32F:g===es&&(U=s.DEPTH_COMPONENT16),U}function y(b,g){return S(b)===!0||b.isFramebufferTexture&&b.minFilter!==Re&&b.minFilter!==ze?Math.log2(Math.max(g.width,g.height))+1:b.mipmaps.length>0?b.mipmaps.length:b.isCompressedTexture&&Array.isArray(b.image)?g.mipmaps.length:1}function I(b){const g=new WeakRef(b);i.get(b).__ref=g,x.add(g),w.register(b,g,g)}function R(b){const g=i.get(b).__ref;g!==void 0&&(x.delete(g),w.unregister(g))}function H(b){z(b.target)}function P(b){L(b.target)}function z(b){b.removeEventListener("dispose",H),R(b),q(b),b.isVideoTexture&&p.delete(b),b.isHTMLTexture&&T.delete(b)}function L(b){b.removeEventListener("dispose",P),R(b),rt(b)}function G(){for(const b of x){const g=b.deref();g!==void 0&&(g.isRenderTarget===!0?L(g):z(g))}x.clear(),T.clear()}function q(b){const g=i.get(b);if(g.__webglInit===void 0)return;const U=b.source,ot=f.get(U);if(ot){const tt=ot[g.__cacheKey];tt.usedTimes--,tt.usedTimes===0&&O(b),Object.keys(ot).length===0&&f.delete(U)}i.remove(b)}function O(b){const g=i.get(b);s.deleteTexture(g.__webglTexture);const U=b.source,ot=f.get(U);delete ot[g.__cacheKey],o.memory.textures--}function rt(b){const g=i.get(b);g.__depthDisposeCallback&&g.__depthDisposeCallback();const U=b.depthTexture;if(U&&U.renderTarget===b&&z(U),b.isWebGLCubeRenderTarget)for(let tt=0;tt<6;tt++){if(Array.isArray(g.__webglFramebuffer[tt]))for(let ut=0;ut<g.__webglFramebuffer[tt].length;ut++)s.deleteFramebuffer(g.__webglFramebuffer[tt][ut]);else s.deleteFramebuffer(g.__webglFramebuffer[tt]);g.__webglDepthbuffer&&s.deleteRenderbuffer(g.__webglDepthbuffer[tt])}else{if(Array.isArray(g.__webglFramebuffer))for(let tt=0;tt<g.__webglFramebuffer.length;tt++)s.deleteFramebuffer(g.__webglFramebuffer[tt]);else s.deleteFramebuffer(g.__webglFramebuffer);if(g.__webglDepthbuffer&&s.deleteRenderbuffer(g.__webglDepthbuffer),g.__webglMultisampledFramebuffer&&s.deleteFramebuffer(g.__webglMultisampledFramebuffer),g.__webglColorRenderbuffer)for(let tt=0;tt<g.__webglColorRenderbuffer.length;tt++)g.__webglColorRenderbuffer[tt]&&s.deleteRenderbuffer(g.__webglColorRenderbuffer[tt]);g.__webglDepthRenderbuffer&&s.deleteRenderbuffer(g.__webglDepthRenderbuffer)}const ot=b.textures;for(let tt=0,ut=ot.length;tt<ut;tt++){const Qt=i.get(ot[tt]);Qt.__webglTexture&&(s.deleteTexture(Qt.__webglTexture),o.memory.textures--),i.remove(ot[tt])}i.remove(b)}let W=0;function X(){W=0}function st(){return W}function Mt(b){W=b}function Dt(){const b=W;return b>=a.maxTextures&&Ut("WebGLTextures: Trying to use "+(b+1)+" texture units while this GPU supports only "+a.maxTextures),W+=1,b}function Y(b){const g=[];return g.push(b.wrapS),g.push(b.wrapT),g.push(b.wrapR||0),g.push(b.magFilter),g.push(b.minFilter),g.push(b.anisotropy),g.push(b.internalFormat),g.push(b.format),g.push(b.type),g.push(b.generateMipmaps),g.push(b.mipmapsAutoUpdate),g.push(b.premultiplyAlpha),g.push(b.flipY),g.push(b.unpackAlignment),g.push(b.colorSpace),g.join()}function xt(b,g){const U=i.get(b);if(b.isVideoTexture&&we(b),b.isRenderTargetTexture===!1&&b.isExternalTexture!==!0&&b.version>0&&U.__version!==b.version){const ot=b.image;if(ot===null)Ut("WebGLRenderer: Texture marked for update but no image data found.");else if(ot.complete===!1)Ut("WebGLRenderer: Texture marked for update but image is incomplete");else{ie(U,b,g);return}}else b.isExternalTexture&&(U.__webglTexture=b.sourceTexture?b.sourceTexture:null);e.bindTexture(s.TEXTURE_2D,U.__webglTexture,s.TEXTURE0+g)}function Et(b,g){const U=i.get(b);if(b.isRenderTargetTexture===!1&&b.version>0&&U.__version!==b.version){ie(U,b,g);return}else b.isExternalTexture&&(U.__webglTexture=b.sourceTexture?b.sourceTexture:null);e.bindTexture(s.TEXTURE_2D_ARRAY,U.__webglTexture,s.TEXTURE0+g)}function it(b,g){const U=i.get(b);if(b.isRenderTargetTexture===!1&&b.version>0&&U.__version!==b.version){ie(U,b,g);return}e.bindTexture(s.TEXTURE_3D,U.__webglTexture,s.TEXTURE0+g)}function at(b,g){const U=i.get(b);if(b.version>0&&U.__version!==b.version){ge(U,b,g);return}e.bindTexture(s.TEXTURE_CUBE_MAP,U.__webglTexture,s.TEXTURE0+g)}const bt={[e2]:s.REPEAT,[Cn]:s.CLAMP_TO_EDGE,[n2]:s.MIRRORED_REPEAT},Zt={[Re]:s.NEAREST,[eo]:s.NEAREST_MIPMAP_NEAREST,[cs]:s.NEAREST_MIPMAP_LINEAR,[ze]:s.LINEAR,[Qa]:s.LINEAR_MIPMAP_NEAREST,[Xn]:s.LINEAR_MIPMAP_LINEAR},kt={[ao]:s.NEVER,[Hr]:s.ALWAYS,[ro]:s.LESS,[Rr]:s.LEQUAL,[oo]:s.EQUAL,[Dr]:s.GEQUAL,[lo]:s.GREATER,[ho]:s.NOTEQUAL};function Nt(b,g){if(g.type===Qn&&t.has("OES_texture_float_linear")===!1&&(g.magFilter===ze||g.magFilter===Qa||g.magFilter===cs||g.magFilter===Xn||g.minFilter===ze||g.minFilter===Qa||g.minFilter===cs||g.minFilter===Xn)&&Ut("WebGLRenderer: Unable to use linear filtering with floating point textures. OES_texture_float_linear not supported on this device."),s.texParameteri(b,s.TEXTURE_WRAP_S,bt[g.wrapS]),s.texParameteri(b,s.TEXTURE_WRAP_T,bt[g.wrapT]),(b===s.TEXTURE_3D||b===s.TEXTURE_2D_ARRAY)&&s.texParameteri(b,s.TEXTURE_WRAP_R,bt[g.wrapR]),s.texParameteri(b,s.TEXTURE_MAG_FILTER,Zt[g.magFilter]),s.texParameteri(b,s.TEXTURE_MIN_FILTER,Zt[g.minFilter]),g.compareFunction&&(s.texParameteri(b,s.TEXTURE_COMPARE_MODE,s.COMPARE_REF_TO_TEXTURE),s.texParameteri(b,s.TEXTURE_COMPARE_FUNC,kt[g.compareFunction])),t.has("EXT_texture_filter_anisotropic")===!0){if(g.magFilter===Re||g.minFilter!==cs&&g.minFilter!==Xn||g.type===Qn&&t.has("OES_texture_float_linear")===!1)return;if(g.anisotropy>1||i.get(g).__currentAnisotropy){const U=t.get("EXT_texture_filter_anisotropic");s.texParameterf(b,U.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(g.anisotropy,a.getMaxAnisotropy())),i.get(g).__currentAnisotropy=g.anisotropy}}}function Pt(b,g){let U=!1;b.__webglInit===void 0&&(b.__webglInit=!0,g.addEventListener("dispose",H),I(g));const ot=g.source;let tt=f.get(ot);tt===void 0&&(tt={},f.set(ot,tt));const ut=Y(g);if(ut!==b.__cacheKey){tt[ut]===void 0&&(tt[ut]={texture:s.createTexture(),usedTimes:0},o.memory.textures++,U=!0),tt[ut].usedTimes++;const Qt=tt[b.__cacheKey];Qt!==void 0&&(tt[b.__cacheKey].usedTimes--,Qt.usedTimes===0&&O(g)),b.__cacheKey=ut,b.__webglTexture=tt[ut].texture}return U}function Rt(b,g,U){return Math.floor(Math.floor(b/U)/g)}function zt(b,g,U,ot){const ut=b.updateRanges;if(ut.length===0)e.texSubImage2D(s.TEXTURE_2D,0,0,0,g.width,g.height,U,ot,g.data);else{ut.sort((C,$)=>C.start-$.start);let Qt=0;for(let C=1;C<ut.length;C++){const $=ut[Qt],j=ut[C],ft=$.start+$.count,ht=Rt(j.start,g.width,4),pt=Rt($.start,g.width,4);j.start<=ft+1&&ht===pt&&Rt(j.start+j.count-1,g.width,4)===ht?$.count=Math.max($.count,j.start+j.count-$.start):(++Qt,ut[Qt]=j)}ut.length=Qt+1;const J=e.getParameter(s.UNPACK_ROW_LENGTH),K=e.getParameter(s.UNPACK_SKIP_PIXELS),mt=e.getParameter(s.UNPACK_SKIP_ROWS);e.pixelStorei(s.UNPACK_ROW_LENGTH,g.width);for(let C=0,$=ut.length;C<$;C++){const j=ut[C],ft=Math.floor(j.start/4),ht=Math.ceil(j.count/4),pt=ft%g.width,Ht=Math.floor(ft/g.width),qt=ht,lt=1;e.pixelStorei(s.UNPACK_SKIP_PIXELS,pt),e.pixelStorei(s.UNPACK_SKIP_ROWS,Ht),e.texSubImage2D(s.TEXTURE_2D,0,pt,Ht,qt,lt,U,ot,g.data)}b.clearUpdateRanges(),e.pixelStorei(s.UNPACK_ROW_LENGTH,J),e.pixelStorei(s.UNPACK_SKIP_PIXELS,K),e.pixelStorei(s.UNPACK_SKIP_ROWS,mt)}}function ie(b,g,U){let ot=s.TEXTURE_2D;(g.isDataArrayTexture||g.isCompressedArrayTexture)&&(ot=s.TEXTURE_2D_ARRAY),g.isData3DTexture&&(ot=s.TEXTURE_3D);const tt=Pt(b,g),ut=g.source;e.bindTexture(ot,b.__webglTexture,s.TEXTURE0+U);const Qt=i.get(ut);if(ut.version!==Qt.__version||tt===!0){if(e.activeTexture(s.TEXTURE0+U),(typeof ImageBitmap<"u"&&g.image instanceof ImageBitmap)===!1){const lt=ee.getPrimaries(ee.workingColorSpace),Ft=g.colorSpace===Zn?null:ee.getPrimaries(g.colorSpace),Xt=g.colorSpace===Zn||lt===Ft?s.NONE:s.BROWSER_DEFAULT_WEBGL;e.pixelStorei(s.UNPACK_FLIP_Y_WEBGL,g.flipY),e.pixelStorei(s.UNPACK_PREMULTIPLY_ALPHA_WEBGL,g.premultiplyAlpha),e.pixelStorei(s.UNPACK_COLORSPACE_CONVERSION_WEBGL,Xt)}e.pixelStorei(s.UNPACK_ALIGNMENT,g.unpackAlignment);let K=M(g.image,!1,a.maxTextureSize);K=It(g,K);const mt=r.convert(g.format,g.colorSpace),C=r.convert(g.type);let $=k(g.internalFormat,mt,C,g.normalized,g.colorSpace,g.isVideoTexture);Nt(ot,g);let j;const ft=g.mipmaps,ht=g.isVideoTexture!==!0,pt=Qt.__version===void 0||tt===!0,Ht=ut.dataReady,qt=y(g,K);if(g.isDepthTexture)$=Q(g.format===qn,g.type),pt&&(ht?e.texStorage2D(s.TEXTURE_2D,1,$,K.width,K.height):e.texImage2D(s.TEXTURE_2D,0,$,K.width,K.height,0,mt,C,null));else if(g.isDataTexture)if(ft.length>0){ht&&pt&&e.texStorage2D(s.TEXTURE_2D,qt,$,ft[0].width,ft[0].height);for(let lt=0,Ft=ft.length;lt<Ft;lt++)j=ft[lt],ht?Ht&&e.texSubImage2D(s.TEXTURE_2D,lt,0,0,j.width,j.height,mt,C,j.data):e.texImage2D(s.TEXTURE_2D,lt,$,j.width,j.height,0,mt,C,j.data);g.generateMipmaps=!1}else ht?(pt&&e.texStorage2D(s.TEXTURE_2D,qt,$,K.width,K.height),Ht&&zt(g,K,mt,C)):e.texImage2D(s.TEXTURE_2D,0,$,K.width,K.height,0,mt,C,K.data);else if(g.isCompressedTexture)if(g.isCompressedArrayTexture){ht&&pt&&e.texStorage3D(s.TEXTURE_2D_ARRAY,qt,$,ft[0].width,ft[0].height,K.depth);for(let lt=0,Ft=ft.length;lt<Ft;lt++)if(j=ft[lt],g.format!==gn)if(mt!==null)if(ht){if(Ht)if(g.layerUpdates.size>0){const Xt=z1(j.width,j.height,g.format,g.type);for(const vt of g.layerUpdates){const oe=j.data.subarray(vt*Xt/j.data.BYTES_PER_ELEMENT,(vt+1)*Xt/j.data.BYTES_PER_ELEMENT);e.compressedTexSubImage3D(s.TEXTURE_2D_ARRAY,lt,0,0,vt,j.width,j.height,1,mt,oe)}}else e.compressedTexSubImage3D(s.TEXTURE_2D_ARRAY,lt,0,0,0,j.width,j.height,K.depth,mt,j.data)}else e.compressedTexImage3D(s.TEXTURE_2D_ARRAY,lt,$,j.width,j.height,K.depth,0,j.data,0,0);else Ut("WebGLRenderer: Attempt to load unsupported compressed texture format in .uploadTexture()");else ht?Ht&&e.texSubImage3D(s.TEXTURE_2D_ARRAY,lt,0,0,0,j.width,j.height,K.depth,mt,C,j.data):e.texImage3D(s.TEXTURE_2D_ARRAY,lt,$,j.width,j.height,K.depth,0,mt,C,j.data);g.layerUpdates.size>0&&g.clearLayerUpdates()}else{ht&&pt&&e.texStorage2D(s.TEXTURE_2D,qt,$,ft[0].width,ft[0].height);for(let lt=0,Ft=ft.length;lt<Ft;lt++)j=ft[lt],g.format!==gn?mt!==null?ht?Ht&&e.compressedTexSubImage2D(s.TEXTURE_2D,lt,0,0,j.width,j.height,mt,j.data):e.compressedTexImage2D(s.TEXTURE_2D,lt,$,j.width,j.height,0,j.data):Ut("WebGLRenderer: Attempt to load unsupported compressed texture format in .uploadTexture()"):ht?Ht&&e.texSubImage2D(s.TEXTURE_2D,lt,0,0,j.width,j.height,mt,C,j.data):e.texImage2D(s.TEXTURE_2D,lt,$,j.width,j.height,0,mt,C,j.data)}else if(g.isDataArrayTexture)if(ht){if(pt&&e.texStorage3D(s.TEXTURE_2D_ARRAY,qt,$,K.width,K.height,K.depth),Ht)if(g.layerUpdates.size>0){const lt=z1(K.width,K.height,g.format,g.type);for(const Ft of g.layerUpdates){const Xt=K.data.subarray(Ft*lt/K.data.BYTES_PER_ELEMENT,(Ft+1)*lt/K.data.BYTES_PER_ELEMENT);e.texSubImage3D(s.TEXTURE_2D_ARRAY,0,0,0,Ft,K.width,K.height,1,mt,C,Xt)}g.clearLayerUpdates()}else e.texSubImage3D(s.TEXTURE_2D_ARRAY,0,0,0,0,K.width,K.height,K.depth,mt,C,K.data)}else e.texImage3D(s.TEXTURE_2D_ARRAY,0,$,K.width,K.height,K.depth,0,mt,C,K.data);else if(g.isData3DTexture)ht?(pt&&e.texStorage3D(s.TEXTURE_3D,qt,$,K.width,K.height,K.depth),Ht&&e.texSubImage3D(s.TEXTURE_3D,0,0,0,0,K.width,K.height,K.depth,mt,C,K.data)):e.texImage3D(s.TEXTURE_3D,0,$,K.width,K.height,K.depth,0,mt,C,K.data);else if(g.isFramebufferTexture){if(pt)if(ht)e.texStorage2D(s.TEXTURE_2D,qt,$,K.width,K.height);else{let lt=K.width,Ft=K.height;for(let Xt=0;Xt<qt;Xt++)e.texImage2D(s.TEXTURE_2D,Xt,$,lt,Ft,0,mt,C,null),lt>>=1,Ft>>=1}}else if(g.isHTMLTexture){if("texElementImage2D"in s){const lt=s.canvas;if(lt.hasAttribute("layoutsubtree")||lt.setAttribute("layoutsubtree","true"),K.parentNode!==lt){lt.appendChild(K),T.add(g),lt.onpaint=Ft=>{const Xt=Ft.changedElements;for(const vt of T)Xt.includes(vt.image)&&(vt.needsUpdate=!0)},lt.requestPaint();return}if(s.texElementImage2D.length===3)s.texElementImage2D(s.TEXTURE_2D,s.RGBA8,K);else{const Xt=s.RGBA,vt=s.RGBA,oe=s.UNSIGNED_BYTE;s.texElementImage2D(s.TEXTURE_2D,0,Xt,vt,oe,K)}s.texParameteri(s.TEXTURE_2D,s.TEXTURE_MIN_FILTER,s.LINEAR),s.texParameteri(s.TEXTURE_2D,s.TEXTURE_WRAP_S,s.CLAMP_TO_EDGE),s.texParameteri(s.TEXTURE_2D,s.TEXTURE_WRAP_T,s.CLAMP_TO_EDGE)}}else if(ft.length>0){if(ht&&pt){const lt=Bt(ft[0]);e.texStorage2D(s.TEXTURE_2D,qt,$,lt.width,lt.height)}for(let lt=0,Ft=ft.length;lt<Ft;lt++)j=ft[lt],ht?Ht&&e.texSubImage2D(s.TEXTURE_2D,lt,0,0,mt,C,j):e.texImage2D(s.TEXTURE_2D,lt,$,mt,C,j);g.generateMipmaps=!1}else if(ht){if(pt){const lt=Bt(K);e.texStorage2D(s.TEXTURE_2D,qt,$,lt.width,lt.height)}Ht&&e.texSubImage2D(s.TEXTURE_2D,0,0,0,mt,C,K)}else e.texImage2D(s.TEXTURE_2D,0,$,mt,C,K);S(g)&&g.mipmapsAutoUpdate===!0&&E(ot),Qt.__version=ut.version,g.onUpdate&&g.onUpdate(g)}b.__version=g.version}function ge(b,g,U){if(g.image.length!==6)return;const ot=Pt(b,g),tt=g.source;e.bindTexture(s.TEXTURE_CUBE_MAP,b.__webglTexture,s.TEXTURE0+U);const ut=i.get(tt);if(tt.version!==ut.__version||ot===!0){e.activeTexture(s.TEXTURE0+U);const Qt=ee.getPrimaries(ee.workingColorSpace),J=g.colorSpace===Zn?null:ee.getPrimaries(g.colorSpace),K=g.colorSpace===Zn||Qt===J?s.NONE:s.BROWSER_DEFAULT_WEBGL;e.pixelStorei(s.UNPACK_FLIP_Y_WEBGL,g.flipY),e.pixelStorei(s.UNPACK_PREMULTIPLY_ALPHA_WEBGL,g.premultiplyAlpha),e.pixelStorei(s.UNPACK_ALIGNMENT,g.unpackAlignment),e.pixelStorei(s.UNPACK_COLORSPACE_CONVERSION_WEBGL,K);const mt=g.isCompressedTexture||g.image[0].isCompressedTexture,C=g.image[0]&&g.image[0].isDataTexture,$=[];for(let vt=0;vt<6;vt++)!mt&&!C?$[vt]=M(g.image[vt],!0,a.maxCubemapSize):$[vt]=C?g.image[vt].image:g.image[vt],$[vt]=It(g,$[vt]);const j=$[0],ft=r.convert(g.format,g.colorSpace),ht=r.convert(g.type);let pt=k(g.internalFormat,ft,ht,g.normalized,g.colorSpace);const Ht=g.isVideoTexture!==!0,qt=ut.__version===void 0||ot===!0,lt=tt.dataReady;let Ft=y(g,j);Nt(s.TEXTURE_CUBE_MAP,g);let Xt;if(g.isDepthTexture){if(pt=Q(g.format===qn,g.type),qt)if(Ht)e.texStorage2D(s.TEXTURE_CUBE_MAP,1,pt,j.width,j.height);else for(let vt=0;vt<6;vt++)e.texImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+vt,0,pt,j.width,j.height,0,ft,ht,null)}else if(mt){Ht&&qt&&e.texStorage2D(s.TEXTURE_CUBE_MAP,Ft,pt,j.width,j.height);for(let vt=0;vt<6;vt++){Xt=$[vt].mipmaps;for(let oe=0;oe<Xt.length;oe++){const be=Xt[oe];g.format!==gn?ft!==null?Ht?lt&&e.compressedTexSubImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+vt,oe,0,0,be.width,be.height,ft,be.data):e.compressedTexImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+vt,oe,pt,be.width,be.height,0,be.data):Ut("WebGLRenderer: Attempt to load unsupported compressed texture format in .setTextureCube()"):Ht?lt&&e.texSubImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+vt,oe,0,0,be.width,be.height,ft,ht,be.data):e.texImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+vt,oe,pt,be.width,be.height,0,ft,ht,be.data)}}}else{if(Xt=g.mipmaps,Ht&&qt){Xt.length>0&&Ft++;const vt=Bt($[0]);e.texStorage2D(s.TEXTURE_CUBE_MAP,Ft,pt,vt.width,vt.height)}for(let vt=0;vt<6;vt++)if(C){Ht?lt&&e.texSubImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+vt,0,0,0,$[vt].width,$[vt].height,ft,ht,$[vt].data):e.texImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+vt,0,pt,$[vt].width,$[vt].height,0,ft,ht,$[vt].data);for(let oe=0;oe<Xt.length;oe++){const Pn=Xt[oe].image[vt].image;Ht?lt&&e.texSubImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+vt,oe+1,0,0,Pn.width,Pn.height,ft,ht,Pn.data):e.texImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+vt,oe+1,pt,Pn.width,Pn.height,0,ft,ht,Pn.data)}}else{Ht?lt&&e.texSubImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+vt,0,0,0,ft,ht,$[vt]):e.texImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+vt,0,pt,ft,ht,$[vt]);for(let oe=0;oe<Xt.length;oe++){const be=Xt[oe];Ht?lt&&e.texSubImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+vt,oe+1,0,0,ft,ht,be.image[vt]):e.texImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+vt,oe+1,pt,ft,ht,be.image[vt])}}}S(g)&&g.mipmapsAutoUpdate===!0&&E(s.TEXTURE_CUBE_MAP),ut.__version=tt.version,g.onUpdate&&g.onUpdate(g)}b.__version=g.version}function de(b,g,U,ot,tt,ut){const Qt=r.convert(U.format,U.colorSpace),J=r.convert(U.type),K=k(U.internalFormat,Qt,J,U.normalized,U.colorSpace),mt=i.get(g),C=i.get(U);if(C.__renderTarget=g,!mt.__hasExternalTextures){const $=Math.max(1,g.width>>ut),j=Math.max(1,g.height>>ut);tt===s.TEXTURE_3D||tt===s.TEXTURE_2D_ARRAY?e.texImage3D(tt,ut,K,$,j,g.depth,0,Qt,J,null):e.texImage2D(tt,ut,K,$,j,0,Qt,J,null)}e.bindFramebuffer(s.FRAMEBUFFER,b),_t(g)?l.framebufferTexture2DMultisampleEXT(s.FRAMEBUFFER,ot,tt,C.__webglTexture,0,fe(g)):(tt===s.TEXTURE_2D||tt>=s.TEXTURE_CUBE_MAP_POSITIVE_X&&tt<=s.TEXTURE_CUBE_MAP_NEGATIVE_Z)&&s.framebufferTexture2D(s.FRAMEBUFFER,ot,tt,C.__webglTexture,ut),e.bindFramebuffer(s.FRAMEBUFFER,null)}function cn(b,g,U){if(s.bindRenderbuffer(s.RENDERBUFFER,b),g.depthBuffer){const ot=g.depthTexture,tt=ot&&ot.isDepthTexture?ot.type:null,ut=Q(g.stencilBuffer,tt),Qt=g.stencilBuffer?s.DEPTH_STENCIL_ATTACHMENT:s.DEPTH_ATTACHMENT;_t(g)?l.renderbufferStorageMultisampleEXT(s.RENDERBUFFER,fe(g),ut,g.width,g.height):U?s.renderbufferStorageMultisample(s.RENDERBUFFER,fe(g),ut,g.width,g.height):s.renderbufferStorage(s.RENDERBUFFER,ut,g.width,g.height),s.framebufferRenderbuffer(s.FRAMEBUFFER,Qt,s.RENDERBUFFER,b)}else{const ot=g.textures;for(let tt=0;tt<ot.length;tt++){const ut=ot[tt],Qt=r.convert(ut.format,ut.colorSpace),J=r.convert(ut.type),K=k(ut.internalFormat,Qt,J,ut.normalized,ut.colorSpace);_t(g)?l.renderbufferStorageMultisampleEXT(s.RENDERBUFFER,fe(g),K,g.width,g.height):U?s.renderbufferStorageMultisample(s.RENDERBUFFER,fe(g),K,g.width,g.height):s.renderbufferStorage(s.RENDERBUFFER,K,g.width,g.height)}}s.bindRenderbuffer(s.RENDERBUFFER,null)}function Ee(b,g,U){const ot=g.isWebGLCubeRenderTarget===!0;if(e.bindFramebuffer(s.FRAMEBUFFER,b),!(g.depthTexture&&g.depthTexture.isDepthTexture))throw new Error("THREE.WebGLTextures: renderTarget.depthTexture must be an instance of THREE.DepthTexture.");const tt=i.get(g.depthTexture);tt.__renderTarget=g;const ut=ot?g.depthTexture.image[0]:g.depthTexture.image;(!tt.__webglTexture||ut.width!==g.width||ut.height!==g.height)&&(ut.width=g.width,ut.height=g.height,g.depthTexture.needsUpdate=!0),ot?at(g.depthTexture,0):xt(g.depthTexture,0);const Qt=tt.__webglTexture,J=fe(g),K=ot?s.TEXTURE_CUBE_MAP_POSITIVE_X+U:s.TEXTURE_2D,mt=g.depthTexture.format===qn?s.DEPTH_STENCIL_ATTACHMENT:s.DEPTH_ATTACHMENT;if(g.depthTexture.format===Jn)_t(g)?l.framebufferTexture2DMultisampleEXT(s.FRAMEBUFFER,mt,K,Qt,0,J):s.framebufferTexture2D(s.FRAMEBUFFER,mt,K,Qt,0);else if(g.depthTexture.format===qn)_t(g)?l.framebufferTexture2DMultisampleEXT(s.FRAMEBUFFER,mt,K,Qt,0,J):s.framebufferTexture2D(s.FRAMEBUFFER,mt,K,Qt,0);else throw new Error("THREE.WebGLTextures: Unknown depthTexture format.")}function je(b){const g=i.get(b),U=b.isWebGLCubeRenderTarget===!0;if(g.__boundDepthTexture!==b.depthTexture){const ot=b.depthTexture;if(g.__depthDisposeCallback&&g.__depthDisposeCallback(),ot){const tt=()=>{delete g.__boundDepthTexture,delete g.__depthDisposeCallback,ot.removeEventListener("dispose",tt)};ot.addEventListener("dispose",tt),g.__depthDisposeCallback=tt}g.__boundDepthTexture=ot}if(b.depthTexture&&!g.__autoAllocateDepthBuffer)if(U)for(let ot=0;ot<6;ot++)Ee(g.__webglFramebuffer[ot],b,ot);else b.texture.mipmaps.length>0?Ee(g.__webglFramebuffer[0],b,0):Ee(g.__webglFramebuffer,b,0);else if(U){g.__webglDepthbuffer=[];for(let ot=0;ot<6;ot++)if(e.bindFramebuffer(s.FRAMEBUFFER,g.__webglFramebuffer[ot]),g.__webglDepthbuffer[ot]===void 0)g.__webglDepthbuffer[ot]=s.createRenderbuffer(),cn(g.__webglDepthbuffer[ot],b,!1);else{const tt=b.stencilBuffer?s.DEPTH_STENCIL_ATTACHMENT:s.DEPTH_ATTACHMENT,ut=g.__webglDepthbuffer[ot];s.bindRenderbuffer(s.RENDERBUFFER,ut),s.framebufferRenderbuffer(s.FRAMEBUFFER,tt,s.RENDERBUFFER,ut)}}else if(b.texture.mipmaps.length>0?e.bindFramebuffer(s.FRAMEBUFFER,g.__webglFramebuffer[0]):e.bindFramebuffer(s.FRAMEBUFFER,g.__webglFramebuffer),g.__webglDepthbuffer===void 0)g.__webglDepthbuffer=s.createRenderbuffer(),cn(g.__webglDepthbuffer,b,!1);else{const tt=b.stencilBuffer?s.DEPTH_STENCIL_ATTACHMENT:s.DEPTH_ATTACHMENT,ut=g.__webglDepthbuffer;s.bindRenderbuffer(s.RENDERBUFFER,ut),s.framebufferRenderbuffer(s.FRAMEBUFFER,tt,s.RENDERBUFFER,ut)}e.bindFramebuffer(s.FRAMEBUFFER,null)}function Ye(b,g,U){const ot=i.get(b);g!==void 0&&de(ot.__webglFramebuffer,b,b.texture,s.COLOR_ATTACHMENT0,s.TEXTURE_2D,0),U!==void 0&&je(b)}function Je(b){const g=b.texture,U=i.get(b),ot=i.get(g);b.addEventListener("dispose",P),I(b);const tt=b.textures,ut=b.isWebGLCubeRenderTarget===!0,Qt=tt.length>1;if(Qt||(ot.__webglTexture===void 0&&(ot.__webglTexture=s.createTexture()),ot.__version=g.version,o.memory.textures++),ut){U.__webglFramebuffer=[];for(let J=0;J<6;J++)if(g.mipmaps.length>0){U.__webglFramebuffer[J]=[];for(let K=0;K<g.mipmaps.length;K++)U.__webglFramebuffer[J][K]=s.createFramebuffer()}else U.__webglFramebuffer[J]=s.createFramebuffer()}else{if(g.mipmaps.length>0){U.__webglFramebuffer=[];for(let J=0;J<g.mipmaps.length;J++)U.__webglFramebuffer[J]=s.createFramebuffer()}else U.__webglFramebuffer=s.createFramebuffer();if(Qt)for(let J=0,K=tt.length;J<K;J++){const mt=i.get(tt[J]);mt.__webglTexture===void 0&&(mt.__webglTexture=s.createTexture(),o.memory.textures++)}if(b.samples>0&&_t(b)===!1){U.__webglMultisampledFramebuffer=s.createFramebuffer(),U.__webglColorRenderbuffer=[],e.bindFramebuffer(s.FRAMEBUFFER,U.__webglMultisampledFramebuffer);for(let J=0;J<tt.length;J++){const K=tt[J];U.__webglColorRenderbuffer[J]=s.createRenderbuffer(),s.bindRenderbuffer(s.RENDERBUFFER,U.__webglColorRenderbuffer[J]);const mt=r.convert(K.format,K.colorSpace),C=r.convert(K.type),$=k(K.internalFormat,mt,C,K.normalized,K.colorSpace,b.isXRRenderTarget===!0),j=fe(b);s.renderbufferStorageMultisample(s.RENDERBUFFER,j,$,b.width,b.height),s.framebufferRenderbuffer(s.FRAMEBUFFER,s.COLOR_ATTACHMENT0+J,s.RENDERBUFFER,U.__webglColorRenderbuffer[J])}s.bindRenderbuffer(s.RENDERBUFFER,null),b.depthBuffer&&(U.__webglDepthRenderbuffer=s.createRenderbuffer(),cn(U.__webglDepthRenderbuffer,b,!0)),e.bindFramebuffer(s.FRAMEBUFFER,null)}}if(ut){e.bindTexture(s.TEXTURE_CUBE_MAP,ot.__webglTexture),Nt(s.TEXTURE_CUBE_MAP,g);for(let J=0;J<6;J++)if(g.mipmaps.length>0)for(let K=0;K<g.mipmaps.length;K++)de(U.__webglFramebuffer[J][K],b,g,s.COLOR_ATTACHMENT0,s.TEXTURE_CUBE_MAP_POSITIVE_X+J,K);else de(U.__webglFramebuffer[J],b,g,s.COLOR_ATTACHMENT0,s.TEXTURE_CUBE_MAP_POSITIVE_X+J,0);S(g)?E(s.TEXTURE_CUBE_MAP):g.mipmaps.length>0&&s.texParameteri(s.TEXTURE_CUBE_MAP,s.TEXTURE_MAX_LEVEL,g.mipmaps.length-1),e.unbindTexture()}else if(Qt){for(let J=0,K=tt.length;J<K;J++){const mt=tt[J],C=i.get(mt);let $=s.TEXTURE_2D;(b.isWebGL3DRenderTarget||b.isWebGLArrayRenderTarget)&&($=b.isWebGL3DRenderTarget?s.TEXTURE_3D:s.TEXTURE_2D_ARRAY),e.bindTexture($,C.__webglTexture),Nt($,mt),de(U.__webglFramebuffer,b,mt,s.COLOR_ATTACHMENT0+J,$,0),S(mt)&&E($)}e.unbindTexture()}else{let J=s.TEXTURE_2D;if((b.isWebGL3DRenderTarget||b.isWebGLArrayRenderTarget)&&(J=b.isWebGL3DRenderTarget?s.TEXTURE_3D:s.TEXTURE_2D_ARRAY),e.bindTexture(J,ot.__webglTexture),Nt(J,g),g.mipmaps.length>0)for(let K=0;K<g.mipmaps.length;K++)de(U.__webglFramebuffer[K],b,g,s.COLOR_ATTACHMENT0,J,K);else de(U.__webglFramebuffer,b,g,s.COLOR_ATTACHMENT0,J,0);S(g)?E(J):g.mipmaps.length>0&&s.texParameteri(J,s.TEXTURE_MAX_LEVEL,g.mipmaps.length-1),e.unbindTexture()}b.depthBuffer&&je(b)}function F(b){const g=b.textures;for(let U=0,ot=g.length;U<ot;U++){const tt=g[U];if(S(tt)&&tt.mipmapsAutoUpdate===!0){const ut=A(b),Qt=i.get(tt).__webglTexture;e.bindTexture(ut,Qt),E(ut),e.unbindTexture()}}}const Ke=[];function me(b){if(b.samples>0){if(_t(b)===!1){const g=b.textures,U=b.width,ot=b.height;let tt=s.COLOR_BUFFER_BIT;const ut=b.stencilBuffer?s.DEPTH_STENCIL_ATTACHMENT:s.DEPTH_ATTACHMENT,Qt=i.get(b),J=g.length>1;if(J)for(let mt=0;mt<g.length;mt++)e.bindFramebuffer(s.FRAMEBUFFER,Qt.__webglMultisampledFramebuffer),s.framebufferRenderbuffer(s.FRAMEBUFFER,s.COLOR_ATTACHMENT0+mt,s.RENDERBUFFER,null),e.bindFramebuffer(s.FRAMEBUFFER,Qt.__webglFramebuffer),s.framebufferTexture2D(s.DRAW_FRAMEBUFFER,s.COLOR_ATTACHMENT0+mt,s.TEXTURE_2D,null,0);e.bindFramebuffer(s.READ_FRAMEBUFFER,Qt.__webglMultisampledFramebuffer),b.texture.mipmaps.length>0?e.bindFramebuffer(s.DRAW_FRAMEBUFFER,Qt.__webglFramebuffer[0]):e.bindFramebuffer(s.DRAW_FRAMEBUFFER,Qt.__webglFramebuffer);for(let mt=0;mt<g.length;mt++){if(b.resolveDepthBuffer&&(b.depthBuffer&&(tt|=s.DEPTH_BUFFER_BIT),b.stencilBuffer&&b.resolveStencilBuffer&&(tt|=s.STENCIL_BUFFER_BIT)),J){s.framebufferRenderbuffer(s.READ_FRAMEBUFFER,s.COLOR_ATTACHMENT0,s.RENDERBUFFER,Qt.__webglColorRenderbuffer[mt]);const C=i.get(g[mt]).__webglTexture;s.framebufferTexture2D(s.DRAW_FRAMEBUFFER,s.COLOR_ATTACHMENT0,s.TEXTURE_2D,C,0)}s.blitFramebuffer(0,0,U,ot,0,0,U,ot,tt,s.NEAREST),h===!0&&(Ke.length=0,Ke.push(s.COLOR_ATTACHMENT0+mt),b.depthBuffer&&b.storeMultisampledDepthBuffer===!1&&Ke.push(ut),s.invalidateFramebuffer(s.READ_FRAMEBUFFER,Ke))}if(e.bindFramebuffer(s.READ_FRAMEBUFFER,null),e.bindFramebuffer(s.DRAW_FRAMEBUFFER,null),J)for(let mt=0;mt<g.length;mt++){e.bindFramebuffer(s.FRAMEBUFFER,Qt.__webglMultisampledFramebuffer),s.framebufferRenderbuffer(s.FRAMEBUFFER,s.COLOR_ATTACHMENT0+mt,s.RENDERBUFFER,Qt.__webglColorRenderbuffer[mt]);const C=i.get(g[mt]).__webglTexture;e.bindFramebuffer(s.FRAMEBUFFER,Qt.__webglFramebuffer),s.framebufferTexture2D(s.DRAW_FRAMEBUFFER,s.COLOR_ATTACHMENT0+mt,s.TEXTURE_2D,C,0)}e.bindFramebuffer(s.DRAW_FRAMEBUFFER,Qt.__webglMultisampledFramebuffer)}else if(b.depthBuffer&&b.storeMultisampledDepthBuffer===!1&&h){const g=b.stencilBuffer?s.DEPTH_STENCIL_ATTACHMENT:s.DEPTH_ATTACHMENT;s.invalidateFramebuffer(s.DRAW_FRAMEBUFFER,[g])}}}function fe(b){return Math.min(a.maxSamples,b.samples)}function _t(b){const g=i.get(b);return b.samples>0&&t.has("WEBGL_multisampled_render_to_texture")===!0&&g.__useRenderToTexture!==!1}function we(b){const g=o.render.frame;p.get(b)!==g&&(p.set(b,g),b.update())}function It(b,g){const U=b.colorSpace,ot=b.format,tt=b.type;return b.isCompressedTexture===!0||b.isVideoTexture===!0||U!==qs&&U!==Zn&&(ee.getTransfer(U)===le?(ot!==gn||tt!==qe)&&Ut("WebGLTextures: sRGB encoded textures have to use RGBAFormat and UnsignedByteType."):ae("WebGLTextures: Unsupported texture color space:",U)),g}function Bt(b){return typeof HTMLImageElement<"u"&&b instanceof HTMLImageElement?(d.width=b.naturalWidth||b.width,d.height=b.naturalHeight||b.height):typeof VideoFrame<"u"&&b instanceof VideoFrame?(d.width=b.displayWidth,d.height=b.displayHeight):(d.width=b.width,d.height=b.height),d}this.allocateTextureUnit=Dt,this.resetTextureUnits=X,this.getTextureUnits=st,this.setTextureUnits=Mt,this.setTexture2D=xt,this.setTexture2DArray=Et,this.setTexture3D=it,this.setTextureCube=at,this.rebindTextures=Ye,this.setupRenderTarget=Je,this.updateRenderTargetMipmap=F,this.updateMultisampleRenderTarget=me,this.setupDepthRenderbuffer=je,this.setupFrameBufferTexture=de,this.useMultisampledRTT=_t,this.dispose=G}function N5(s,t){function e(i,a=Zn){let r;const o=ee.getTransfer(a);if(i===qe)return s.UNSIGNED_BYTE;if(i===V2)return s.UNSIGNED_SHORT_4_4_4_4;if(i===U2)return s.UNSIGNED_SHORT_5_5_5_1;if(i===kr)return s.UNSIGNED_INT_5_9_9_9_REV;if(i===Sr)return s.UNSIGNED_INT_10F_11F_11F_REV;if(i===Er)return s.BYTE;if(i===br)return s.SHORT;if(i===es)return s.UNSIGNED_SHORT;if(i===N2)return s.INT;if(i===vn)return s.UNSIGNED_INT;if(i===Qn)return s.FLOAT;if(i===wn)return s.HALF_FLOAT;if(i===Ar)return s.ALPHA;if(i===Cr)return s.RGB;if(i===gn)return s.RGBA;if(i===Jn)return s.DEPTH_COMPONENT;if(i===qn)return s.DEPTH_STENCIL;if(i===Lr)return s.RED;if(i===B2)return s.RED_INTEGER;if(i===oi)return s.RG;if(i===O2)return s.RG_INTEGER;if(i===z2)return s.RGBA_INTEGER;if(i===Vs||i===Us||i===Bs||i===Os)if(o===le)if(r=t.get("WEBGL_compressed_texture_s3tc_srgb"),r!==null){if(i===Vs)return r.COMPRESSED_SRGB_S3TC_DXT1_EXT;if(i===Us)return r.COMPRESSED_SRGB_ALPHA_S3TC_DXT1_EXT;if(i===Bs)return r.COMPRESSED_SRGB_ALPHA_S3TC_DXT3_EXT;if(i===Os)return r.COMPRESSED_SRGB_ALPHA_S3TC_DXT5_EXT}else return null;else if(r=t.get("WEBGL_compressed_texture_s3tc"),r!==null){if(i===Vs)return r.COMPRESSED_RGB_S3TC_DXT1_EXT;if(i===Us)return r.COMPRESSED_RGBA_S3TC_DXT1_EXT;if(i===Bs)return r.COMPRESSED_RGBA_S3TC_DXT3_EXT;if(i===Os)return r.COMPRESSED_RGBA_S3TC_DXT5_EXT}else return null;if(i===i2||i===s2||i===a2||i===r2)if(r=t.get("WEBGL_compressed_texture_pvrtc"),r!==null){if(i===i2)return r.COMPRESSED_RGB_PVRTC_4BPPV1_IMG;if(i===s2)return r.COMPRESSED_RGB_PVRTC_2BPPV1_IMG;if(i===a2)return r.COMPRESSED_RGBA_PVRTC_4BPPV1_IMG;if(i===r2)return r.COMPRESSED_RGBA_PVRTC_2BPPV1_IMG}else return null;if(i===o2||i===l2||i===d2||i===h2||i===c2||i===Ws||i===u2)if(r=t.get("WEBGL_compressed_texture_etc"),r!==null){if(i===o2||i===l2)return o===le?r.COMPRESSED_SRGB8_ETC2:r.COMPRESSED_RGB8_ETC2;if(i===d2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ETC2_EAC:r.COMPRESSED_RGBA8_ETC2_EAC;if(i===h2)return r.COMPRESSED_R11_EAC;if(i===c2)return r.COMPRESSED_SIGNED_R11_EAC;if(i===Ws)return r.COMPRESSED_RG11_EAC;if(i===u2)return r.COMPRESSED_SIGNED_RG11_EAC}else return null;if(i===p2||i===m2||i===f2||i===T2||i===Q2||i===g2||i===x2||i===_2||i===v2||i===w2||i===y2||i===M2||i===E2||i===b2)if(r=t.get("WEBGL_compressed_texture_astc"),r!==null){if(i===p2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ASTC_4x4_KHR:r.COMPRESSED_RGBA_ASTC_4x4_KHR;if(i===m2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ASTC_5x4_KHR:r.COMPRESSED_RGBA_ASTC_5x4_KHR;if(i===f2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ASTC_5x5_KHR:r.COMPRESSED_RGBA_ASTC_5x5_KHR;if(i===T2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ASTC_6x5_KHR:r.COMPRESSED_RGBA_ASTC_6x5_KHR;if(i===Q2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ASTC_6x6_KHR:r.COMPRESSED_RGBA_ASTC_6x6_KHR;if(i===g2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ASTC_8x5_KHR:r.COMPRESSED_RGBA_ASTC_8x5_KHR;if(i===x2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ASTC_8x6_KHR:r.COMPRESSED_RGBA_ASTC_8x6_KHR;if(i===_2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ASTC_8x8_KHR:r.COMPRESSED_RGBA_ASTC_8x8_KHR;if(i===v2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ASTC_10x5_KHR:r.COMPRESSED_RGBA_ASTC_10x5_KHR;if(i===w2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ASTC_10x6_KHR:r.COMPRESSED_RGBA_ASTC_10x6_KHR;if(i===y2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ASTC_10x8_KHR:r.COMPRESSED_RGBA_ASTC_10x8_KHR;if(i===M2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ASTC_10x10_KHR:r.COMPRESSED_RGBA_ASTC_10x10_KHR;if(i===E2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ASTC_12x10_KHR:r.COMPRESSED_RGBA_ASTC_12x10_KHR;if(i===b2)return o===le?r.COMPRESSED_SRGB8_ALPHA8_ASTC_12x12_KHR:r.COMPRESSED_RGBA_ASTC_12x12_KHR}else return null;if(i===k2||i===S2||i===A2)if(r=t.get("EXT_texture_compression_bptc"),r!==null){if(i===k2)return o===le?r.COMPRESSED_SRGB_ALPHA_BPTC_UNORM_EXT:r.COMPRESSED_RGBA_BPTC_UNORM_EXT;if(i===S2)return r.COMPRESSED_RGB_BPTC_SIGNED_FLOAT_EXT;if(i===A2)return r.COMPRESSED_RGB_BPTC_UNSIGNED_FLOAT_EXT}else return null;if(i===C2||i===L2||i===Xs||i===R2)if(r=t.get("EXT_texture_compression_rgtc"),r!==null){if(i===C2)return r.COMPRESSED_RED_RGTC1_EXT;if(i===L2)return r.COMPRESSED_SIGNED_RED_RGTC1_EXT;if(i===Xs)return r.COMPRESSED_RED_GREEN_RGTC2_EXT;if(i===R2)return r.COMPRESSED_SIGNED_RED_GREEN_RGTC2_EXT}else return null;return i===Fi?s.UNSIGNED_INT_24_8:s[i]!==void 0?s[i]:null}return{convert:e}}const V5=`
void main() {

	gl_Position = vec4( position, 1.0 );

}`,U5=`
uniform sampler2DArray depthColor;
uniform float depthWidth;
uniform float depthHeight;

void main() {

	vec2 coord = vec2( gl_FragCoord.x / depthWidth, gl_FragCoord.y / depthHeight );

	if ( coord.x >= 1.0 ) {

		gl_FragDepth = texture( depthColor, vec3( coord.x - 1.0, coord.y, 1 ) ).r;

	} else {

		gl_FragDepth = texture( depthColor, vec3( coord.x, coord.y, 0 ) ).r;

	}

}`;class B5{constructor(){this.texture=null,this.mesh=null,this.depthNear=0,this.depthFar=0}init(t,e){if(this.texture===null){const i=new Yr(t.texture);(t.depthNear!==e.depthNear||t.depthFar!==e.depthFar)&&(this.depthNear=t.depthNear,this.depthFar=t.depthFar),this.texture=i}}getMesh(t){if(this.texture!==null&&this.mesh===null){const e=t.cameras[0].viewport,i=new li({vertexShader:V5,fragmentShader:U5,uniforms:{depthColor:{value:this.texture},depthWidth:{value:e.z},depthHeight:{value:e.w}}});this.mesh=new dn(new oa(20,20),i)}return this.mesh}reset(){this.texture=null,this.mesh=null}getDepthTexture(){return this.texture}}class O5 extends hi{constructor(t,e){super();const i=this;let a=null,r=1,o=null,l="local-floor",h=1,d=null,p=null,T=null,u=null,f=null,x=null;const w=typeof XRWebGLBinding<"u",m=new B5,c={},M=e.getContextAttributes();let S=null,E=null;const A=[],k=[],Q=new Wt;let y=null,I=null;const R=new on;R.viewport=new Qe;const H=new on;H.viewport=new Qe;const P=[R,H],z=new tl;let L=null,G=null;this.cameraAutoUpdate=!0,this.enabled=!1,this.isPresenting=!1,this.getController=function(Y){let xt=A[Y];return xt===void 0&&(xt=new ba,A[Y]=xt),xt.getTargetRaySpace()},this.getControllerGrip=function(Y){let xt=A[Y];return xt===void 0&&(xt=new ba,A[Y]=xt),xt.getGripSpace()},this.getHand=function(Y){let xt=A[Y];return xt===void 0&&(xt=new ba,A[Y]=xt),xt.getHandSpace()};function q(Y){const xt=k.indexOf(Y.inputSource);if(xt===-1)return;const Et=A[xt];Et!==void 0&&(Et.update(Y.inputSource,Y.frame,d||o),Et.dispatchEvent({type:Y.type,data:Y.inputSource}))}function O(){a.removeEventListener("select",q),a.removeEventListener("selectstart",q),a.removeEventListener("selectend",q),a.removeEventListener("squeeze",q),a.removeEventListener("squeezestart",q),a.removeEventListener("squeezeend",q),a.removeEventListener("end",O),a.removeEventListener("inputsourceschange",rt);for(let Y=0;Y<A.length;Y++){const xt=k[Y];xt!==null&&(k[Y]=null,A[Y].disconnect(xt))}L=null,G=null,m.reset();for(const Y in c)delete c[Y];if(t.setRenderTarget(S),f=null,u=null,T=null,a=null,E=null,Dt.stop(),i.isPresenting=!1,t.setPixelRatio(y),t.setSize(Q.width,Q.height,!1),I!==null){const Y=I.camera;Y.fov=I.fov,Y.zoom=I.zoom,Y.updateProjectionMatrix(),I=null}i.dispatchEvent({type:"sessionend"})}this.setFramebufferScaleFactor=function(Y){r=Y,i.isPresenting===!0&&Ut("WebXRManager: Cannot change framebuffer scale while presenting.")},this.setReferenceSpaceType=function(Y){l=Y,i.isPresenting===!0&&Ut("WebXRManager: Cannot change reference space type while presenting.")},this.getReferenceSpace=function(){return d||o},this.setReferenceSpace=function(Y){d=Y},this.getBaseLayer=function(){return u!==null?u:f},this.getBinding=function(){return T===null&&w&&(T=new XRWebGLBinding(a,e)),T},this.getFrame=function(){return x},this.getSession=function(){return a},this.setSession=async function(Y){if(a=Y,a!==null){if(S=t.getRenderTarget(),a.addEventListener("select",q),a.addEventListener("selectstart",q),a.addEventListener("selectend",q),a.addEventListener("squeeze",q),a.addEventListener("squeezestart",q),a.addEventListener("squeezeend",q),a.addEventListener("end",O),a.addEventListener("inputsourceschange",rt),M.xrCompatible!==!0&&await e.makeXRCompatible(),y=t.getPixelRatio(),t.getSize(Q),w&&"createProjectionLayer"in XRWebGLBinding.prototype){let Et=null,it=null,at=null;M.depth&&(at=M.stencil?e.DEPTH24_STENCIL8:e.DEPTH_COMPONENT24,Et=M.stencil?qn:Jn,it=M.stencil?Fi:vn);const bt={colorFormat:e.RGBA8,depthFormat:at,scaleFactor:r};T=this.getBinding(),u=T.createProjectionLayer(bt),a.updateRenderState({layers:[u]}),t.setPixelRatio(1),t.setSize(u.textureWidth,u.textureHeight,!1),E=new xn(u.textureWidth,u.textureHeight,{format:gn,type:qe,depthTexture:new Pi(u.textureWidth,u.textureHeight,it,void 0,void 0,void 0,void 0,void 0,void 0,Et),stencilBuffer:M.stencil,colorSpace:t.outputColorSpace,samples:M.antialias?4:0,resolveDepthBuffer:u.ignoreDepthValues===!1,resolveStencilBuffer:u.ignoreDepthValues===!1,storeMultisampledDepthBuffer:u.ignoreDepthValues===!1,storeMultisampledStencilBuffer:u.ignoreDepthValues===!1})}else{const Et={antialias:M.antialias,alpha:!0,depth:M.depth,stencil:M.stencil,framebufferScaleFactor:r};f=new XRWebGLLayer(a,e,Et),a.updateRenderState({baseLayer:f}),t.setPixelRatio(1),t.setSize(f.framebufferWidth,f.framebufferHeight,!1),E=new xn(f.framebufferWidth,f.framebufferHeight,{format:gn,type:qe,colorSpace:t.outputColorSpace,stencilBuffer:M.stencil,resolveDepthBuffer:f.ignoreDepthValues===!1,resolveStencilBuffer:f.ignoreDepthValues===!1,storeMultisampledDepthBuffer:f.ignoreDepthValues===!1,storeMultisampledStencilBuffer:f.ignoreDepthValues===!1})}E.isXRRenderTarget=!0,this.setFoveation(h),d=null,o=await a.requestReferenceSpace(l),Dt.setContext(a),Dt.start(),i.isPresenting=!0,i.dispatchEvent({type:"sessionstart"})}},this.getEnvironmentBlendMode=function(){if(a!==null)return a.environmentBlendMode},this.getDepthTexture=function(){return m.getDepthTexture()};function rt(Y){for(let xt=0;xt<Y.removed.length;xt++){const Et=Y.removed[xt],it=k.indexOf(Et);it>=0&&(k[it]=null,A[it].disconnect(Et))}for(let xt=0;xt<Y.added.length;xt++){const Et=Y.added[xt];let it=k.indexOf(Et);if(it===-1){for(let bt=0;bt<A.length;bt++)if(bt>=k.length){k.push(Et),it=bt;break}else if(k[bt]===null){k[bt]=Et,it=bt;break}if(it===-1)break}const at=A[it];at&&at.connect(Et)}}function W(Y,xt){xt===null?Y.matrixWorld.copy(Y.matrix):Y.matrixWorld.multiplyMatrices(xt.matrixWorld,Y.matrix),Y.matrixWorldInverse.copy(Y.matrixWorld).invert()}this.updateCamera=function(Y){if(a===null)return;let xt=Y.near,Et=Y.far;m.texture!==null&&(m.depthNear>0&&(xt=m.depthNear),m.depthFar>0&&(Et=m.depthFar)),z.near=H.near=R.near=xt,z.far=H.far=R.far=Et,(L!==z.near||G!==z.far)&&(a.updateRenderState({depthNear:z.near,depthFar:z.far}),L=z.near,G=z.far),z.layers.mask=Y.layers.mask|6,R.layers.mask=z.layers.mask&-5,H.layers.mask=z.layers.mask&-3;const it=Y.parent,at=z.cameras;W(z,it);for(let bt=0;bt<at.length;bt++)W(at[bt],it);z.projectionMatrix.copy(R.projectionMatrix),z.projectionMatrixInverse.copy(R.projectionMatrixInverse),I===null&&Y.isPerspectiveCamera&&(I={camera:Y,fov:Y.fov,zoom:Y.zoom}),X(Y,z,it)};function X(Y,xt,Et){Et===null?Y.matrix.copy(xt.matrixWorld):(Y.matrix.copy(Et.matrixWorld),Y.matrix.invert(),Y.matrix.multiply(xt.matrixWorld)),Y.matrix.decompose(Y.position,Y.quaternion,Y.scale),Y.updateMatrixWorld(!0),Y.projectionMatrix.copy(xt.projectionMatrix),Y.projectionMatrixInverse.copy(xt.projectionMatrixInverse),Y.isPerspectiveCamera&&(Y.fov=H2*2*Math.atan(1/Y.projectionMatrix.elements[5]),Y.zoom=1)}this.getCamera=function(){return z},this.getFoveation=function(){if(!(u===null&&f===null))return h},this.setFoveation=function(Y){h=Y,u!==null&&(u.fixedFoveation=Y),f!==null&&f.fixedFoveation!==void 0&&(f.fixedFoveation=Y)},this.hasDepthSensing=function(){return m.texture!==null},this.getDepthSensingMesh=function(){return m.getMesh(z)},this.getCameraTexture=function(Y){return c[Y]};let st=null;function Mt(Y,xt){if(p=xt.getViewerPose(d||o),x=xt,p!==null){const Et=p.views;f!==null&&(t.setRenderTargetFramebuffer(E,f.framebuffer),t.setRenderTarget(E));let it=!1;Et.length!==z.cameras.length&&(z.cameras.length=0,it=!0);for(let kt=0;kt<Et.length;kt++){const Nt=Et[kt];let Pt=null;if(f!==null)Pt=f.getViewport(Nt);else{const zt=T.getViewSubImage(u,Nt);Pt=zt.viewport,kt===0&&(t.setRenderTargetTextures(E,zt.colorTexture,zt.depthStencilTexture),t.setRenderTarget(E))}let Rt=P[kt];Rt===void 0&&(Rt=new on,Rt.layers.enable(kt),Rt.viewport=new Qe,P[kt]=Rt),Rt.matrix.fromArray(Nt.transform.matrix),Rt.matrix.decompose(Rt.position,Rt.quaternion,Rt.scale),Rt.projectionMatrix.fromArray(Nt.projectionMatrix),Rt.projectionMatrixInverse.copy(Rt.projectionMatrix).invert(),Rt.viewport.set(Pt.x,Pt.y,Pt.width,Pt.height),kt===0&&(z.matrix.copy(Rt.matrix),z.matrix.decompose(z.position,z.quaternion,z.scale)),it===!0&&z.cameras.push(Rt)}const at=a.enabledFeatures;if(at&&at.includes("depth-sensing")&&a.depthUsage=="gpu-optimized"&&w){T=i.getBinding();const kt=T.getDepthInformation(Et[0]);kt&&kt.isValid&&kt.texture&&m.init(kt,a.renderState)}if(at&&at.includes("camera-access")&&w){t.state.unbindTexture(),T=i.getBinding();for(let kt=0;kt<Et.length;kt++){const Nt=Et[kt].camera;if(Nt){let Pt=c[Nt];Pt||(Pt=new Yr,c[Nt]=Pt);const Rt=T.getCameraImage(Nt);Pt.sourceTexture=Rt}}}}for(let Et=0;Et<A.length;Et++){const it=k[Et],at=A[Et];it!==null&&at!==void 0&&at.update(it,xt,d||o)}st&&st(Y,xt),xt.detectedPlanes&&i.dispatchEvent({type:"planesdetected",data:xt}),x=null}const Dt=new e3;Dt.setAnimationLoop(Mt),this.setAnimationLoop=function(Y){st=Y},this.dispose=function(){}}}const z5=new pe,c3=new Ot;c3.set(-1,0,0,0,1,0,0,0,1);function G5(s,t){function e(m,c){m.matrixAutoUpdate===!0&&m.updateMatrix(),c.value.copy(m.matrix)}function i(m,c){c.color.getRGB(m.fogColor.value,Jr(s)),c.isFog?(m.fogNear.value=c.near,m.fogFar.value=c.far):c.isFogExp2&&(m.fogDensity.value=c.density)}function a(m,c,M,S,E){c.isNodeMaterial?c.uniformsNeedUpdate=!1:c.isMeshBasicMaterial?r(m,c):c.isMeshLambertMaterial?(r(m,c),c.envMap&&(m.envMapIntensity.value=c.envMapIntensity)):c.isMeshToonMaterial?(r(m,c),T(m,c)):c.isMeshPhongMaterial?(r(m,c),p(m,c),c.envMap&&(m.envMapIntensity.value=c.envMapIntensity)):c.isMeshStandardMaterial?(r(m,c),u(m,c),c.isMeshPhysicalMaterial&&f(m,c,E)):c.isMeshMatcapMaterial?(r(m,c),x(m,c)):c.isMeshDepthMaterial?r(m,c):c.isMeshDistanceMaterial?(r(m,c),w(m,c)):c.isMeshNormalMaterial?r(m,c):c.isLineBasicMaterial?(o(m,c),c.isLineDashedMaterial&&l(m,c)):c.isPointsMaterial?h(m,c,M,S):c.isSpriteMaterial?d(m,c):c.isShadowMaterial?(m.color.value.copy(c.color),m.opacity.value=c.opacity):c.isShaderMaterial&&(c.uniformsNeedUpdate=!1)}function r(m,c){m.opacity.value=c.opacity,c.color&&m.diffuse.value.copy(c.color),c.emissive&&m.emissive.value.copy(c.emissive).multiplyScalar(c.emissiveIntensity),c.map&&(m.map.value=c.map,e(c.map,m.mapTransform)),c.alphaMap&&(m.alphaMap.value=c.alphaMap,e(c.alphaMap,m.alphaMapTransform)),c.bumpMap&&(m.bumpMap.value=c.bumpMap,e(c.bumpMap,m.bumpMapTransform),m.bumpScale.value=c.bumpScale,c.side===Ge&&(m.bumpScale.value*=-1)),c.normalMap&&(m.normalMap.value=c.normalMap,e(c.normalMap,m.normalMapTransform),m.normalScale.value.copy(c.normalScale),c.side===Ge&&m.normalScale.value.negate()),c.displacementMap&&(m.displacementMap.value=c.displacementMap,e(c.displacementMap,m.displacementMapTransform),m.displacementScale.value=c.displacementScale,m.displacementBias.value=c.displacementBias),c.emissiveMap&&(m.emissiveMap.value=c.emissiveMap,e(c.emissiveMap,m.emissiveMapTransform)),c.specularMap&&(m.specularMap.value=c.specularMap,e(c.specularMap,m.specularMapTransform)),c.alphaTest>0&&(m.alphaTest.value=c.alphaTest);const M=t.get(c),S=M.envMap,E=M.envMapRotation;S&&(m.envMap.value=S,m.envMapRotation.value.setFromMatrix4(z5.makeRotationFromEuler(E)).transpose(),S.isCubeTexture&&S.isRenderTargetTexture===!1&&m.envMapRotation.value.premultiply(c3),m.reflectivity.value=c.reflectivity,m.ior.value=c.ior,m.refractionRatio.value=c.refractionRatio),c.lightMap&&(m.lightMap.value=c.lightMap,m.lightMapIntensity.value=c.lightMapIntensity,e(c.lightMap,m.lightMapTransform)),c.aoMap&&(m.aoMap.value=c.aoMap,m.aoMapIntensity.value=c.aoMapIntensity,e(c.aoMap,m.aoMapTransform))}function o(m,c){m.diffuse.value.copy(c.color),m.opacity.value=c.opacity,c.map&&(m.map.value=c.map,e(c.map,m.mapTransform))}function l(m,c){m.dashSize.value=c.dashSize,m.totalSize.value=c.dashSize+c.gapSize,m.scale.value=c.scale}function h(m,c,M,S){m.diffuse.value.copy(c.color),m.opacity.value=c.opacity,m.size.value=c.size*M,m.scale.value=S*.5,c.map&&(m.map.value=c.map,e(c.map,m.uvTransform)),c.alphaMap&&(m.alphaMap.value=c.alphaMap,e(c.alphaMap,m.alphaMapTransform)),c.alphaTest>0&&(m.alphaTest.value=c.alphaTest)}function d(m,c){m.diffuse.value.copy(c.color),m.opacity.value=c.opacity,m.rotation.value=c.rotation,c.map&&(m.map.value=c.map,e(c.map,m.mapTransform)),c.alphaMap&&(m.alphaMap.value=c.alphaMap,e(c.alphaMap,m.alphaMapTransform)),c.alphaTest>0&&(m.alphaTest.value=c.alphaTest)}function p(m,c){m.specular.value.copy(c.specular),m.shininess.value=Math.max(c.shininess,1e-4)}function T(m,c){c.gradientMap&&(m.gradientMap.value=c.gradientMap)}function u(m,c){m.metalness.value=c.metalness,c.metalnessMap&&(m.metalnessMap.value=c.metalnessMap,e(c.metalnessMap,m.metalnessMapTransform)),m.roughness.value=c.roughness,c.roughnessMap&&(m.roughnessMap.value=c.roughnessMap,e(c.roughnessMap,m.roughnessMapTransform)),c.envMap&&(m.envMapIntensity.value=c.envMapIntensity)}function f(m,c,M){m.ior.value=c.ior,c.diffuseRoughness>0&&(m.diffuseRoughness.value=c.diffuseRoughness,c.diffuseRoughnessMap&&(m.diffuseRoughnessMap.value=c.diffuseRoughnessMap,e(c.diffuseRoughnessMap,m.diffuseRoughnessMapTransform))),c.sheen>0&&(m.sheenColor.value.copy(c.sheenColor).multiplyScalar(c.sheen),m.sheenRoughness.value=c.sheenRoughness,c.sheenColorMap&&(m.sheenColorMap.value=c.sheenColorMap,e(c.sheenColorMap,m.sheenColorMapTransform)),c.sheenRoughnessMap&&(m.sheenRoughnessMap.value=c.sheenRoughnessMap,e(c.sheenRoughnessMap,m.sheenRoughnessMapTransform))),c.clearcoat>0&&(m.clearcoat.value=c.clearcoat,m.clearcoatRoughness.value=c.clearcoatRoughness,c.clearcoatMap&&(m.clearcoatMap.value=c.clearcoatMap,e(c.clearcoatMap,m.clearcoatMapTransform)),c.clearcoatRoughnessMap&&(m.clearcoatRoughnessMap.value=c.clearcoatRoughnessMap,e(c.clearcoatRoughnessMap,m.clearcoatRoughnessMapTransform)),c.clearcoatNormalMap&&(m.clearcoatNormalMap.value=c.clearcoatNormalMap,e(c.clearcoatNormalMap,m.clearcoatNormalMapTransform),m.clearcoatNormalScale.value.copy(c.clearcoatNormalScale),c.side===Ge&&m.clearcoatNormalScale.value.negate())),c.dispersion>0&&(m.dispersion.value=c.dispersion),c.retroreflectivity>0&&(m.retroreflectivity.value=c.retroreflectivity),c.iridescence>0&&(m.iridescence.value=c.iridescence,m.iridescenceIOR.value=c.iridescenceIOR,m.iridescenceThicknessMinimum.value=c.iridescenceThicknessMinimum,m.iridescenceThicknessMaximum.value=c.iridescenceThicknessMaximum,c.iridescenceMap&&(m.iridescenceMap.value=c.iridescenceMap,e(c.iridescenceMap,m.iridescenceMapTransform)),c.iridescenceThicknessMap&&(m.iridescenceThicknessMap.value=c.iridescenceThicknessMap,e(c.iridescenceThicknessMap,m.iridescenceThicknessMapTransform))),c.transmission>0&&(m.transmission.value=c.transmission,m.transmissionSamplerMap.value=M.texture,m.transmissionSamplerSize.value.set(M.width,M.height),c.transmissionMap&&(m.transmissionMap.value=c.transmissionMap,e(c.transmissionMap,m.transmissionMapTransform)),m.thickness.value=c.thickness,c.thicknessMap&&(m.thicknessMap.value=c.thicknessMap,e(c.thicknessMap,m.thicknessMapTransform)),m.attenuationDistance.value=c.attenuationDistance,m.attenuationColor.value.copy(c.attenuationColor)),c.anisotropy>0&&(m.anisotropyVector.value.set(c.anisotropy*Math.cos(c.anisotropyRotation),c.anisotropy*Math.sin(c.anisotropyRotation)),c.anisotropyMap&&(m.anisotropyMap.value=c.anisotropyMap,e(c.anisotropyMap,m.anisotropyMapTransform))),m.specularIntensity.value=c.specularIntensity,m.specularColor.value.copy(c.specularColor),c.specularColorMap&&(m.specularColorMap.value=c.specularColorMap,e(c.specularColorMap,m.specularColorMapTransform)),c.specularIntensityMap&&(m.specularIntensityMap.value=c.specularIntensityMap,e(c.specularIntensityMap,m.specularIntensityMapTransform))}function x(m,c){c.matcap&&(m.matcap.value=c.matcap)}function w(m,c){const M=t.get(c).light;m.referencePosition.value.setFromMatrixPosition(M.matrixWorld),m.nearDistance.value=M.shadow.camera.near,m.farDistance.value=M.shadow.camera.far}return{refreshFogUniforms:i,refreshMaterialUniforms:a}}function Z5(s,t,e,i){let a={},r={};function o(M,S){const E=S.program;i.uniformBlockBinding(M,E,a[M.id])}function l(M,S){let E=a[M.id];E===void 0&&(x(M),E=h(M),a[M.id]=E,M.addEventListener("dispose",m));const A=S.program;i.updateUBOMapping(M,A);const k=t.render.frame;r[M.id]!==k&&(d(M),r[M.id]=k)}function h(M){const S=s.createBuffer(),E=M.__size,A=M.usage;return s.bindBuffer(s.UNIFORM_BUFFER,S),s.bufferData(s.UNIFORM_BUFFER,E,A),s.bindBuffer(s.UNIFORM_BUFFER,null),S}function d(M){const S=a[M.id],E=M.uniforms,A=M.__cache;s.bindBuffer(s.UNIFORM_BUFFER,S);for(let k=0,Q=E.length;k<Q;k++){const y=E[k];if(Array.isArray(y))for(let I=0,R=y.length;I<R;I++)p(y[I],k,I,A);else p(y,k,0,A)}s.bindBuffer(s.UNIFORM_BUFFER,null)}function p(M,S,E,A){if(u(M,S,E,A)===!0){const k=M.__offset,Q=M.value;if(Array.isArray(Q)){let y=0;for(let I=0;I<Q.length;I++){const R=Q[I],H=w(R,!0);T(R,M.__data,y),y+=H.storage/Float32Array.BYTES_PER_ELEMENT}}else T(Q,M.__data,0);s.bufferSubData(s.UNIFORM_BUFFER,k,M.__data)}}function T(M,S,E){typeof M=="number"||typeof M=="boolean"?S[E]=M:M.isMatrix3?(S[E]=M.elements[0],S[E+1]=M.elements[1],S[E+2]=M.elements[2],S[E+3]=0,S[E+4]=M.elements[3],S[E+5]=M.elements[4],S[E+6]=M.elements[5],S[E+7]=0,S[E+8]=M.elements[6],S[E+9]=M.elements[7],S[E+10]=M.elements[8],S[E+11]=0):ArrayBuffer.isView(M)?S.set(M.subarray(0,S.length-E),E):M.toArray(S,E)}function u(M,S,E,A){const k=M.value,Q=S+"_"+E;if(Array.isArray(k)){A[Q]===void 0&&(A[Q]=[]);const y=A[Q];let I=!1;for(let R=0;R<k.length;R++)f(k[R],y,R)===!0&&(I=!0);return I}return f(k,A,Q)}function f(M,S,E){if(S[E]===void 0)return typeof M=="number"||typeof M=="boolean"?S[E]=M:ArrayBuffer.isView(M)?S[E]=M.slice():S[E]=M.clone(),!0;{const A=S[E];if(typeof M=="number"||typeof M=="boolean"){if(A!==M)return S[E]=M,!0}else{if(ArrayBuffer.isView(M))return!0;if(A.equals(M)===!1)return A.copy(M),!0}}return!1}function x(M){const S=M.uniforms;let E=0;const A=16;for(let Q=0,y=S.length;Q<y;Q++){const I=Array.isArray(S[Q])?S[Q]:[S[Q]];for(let R=0,H=I.length;R<H;R++){const P=I[R],z=Array.isArray(P.value)?P.value:[P.value],L=Array.isArray(S[Q])||Array.isArray(P.value);let G=E;for(let O=0,rt=z.length;O<rt;O++){const W=z[O],X=w(W,L),st=E%A,Mt=st%X.boundary,Dt=st+Mt;E+=Mt,Dt!==0&&A-Dt<X.storage&&(E+=A-Dt),O===0&&(G=E),E+=X.storage}const q=P.type==="int"?Int32Array:P.type==="uint"?Uint32Array:Float32Array;P.__data=new q((E-G)/Float32Array.BYTES_PER_ELEMENT),P.__offset=G}}const k=E%A;return k>0&&(E+=A-k),M.__size=E,M.__cache={},this}function w(M,S){const E={boundary:0,storage:0};return typeof M=="number"||typeof M=="boolean"?(E.boundary=4,E.storage=4):M.isVector2?(E.boundary=8,E.storage=8):M.isVector3||M.isColor?(E.boundary=16,E.storage=12):M.isVector4?(E.boundary=16,E.storage=16):M.isMatrix3?(E.boundary=16,E.storage=48):M.isMatrix4?(E.boundary=16,E.storage=64):M.isTexture?Ut("WebGLRenderer: Texture samplers can not be part of an uniforms group."):ArrayBuffer.isView(M)?(E.boundary=16,E.storage=M.byteLength):Ut("WebGLRenderer: Unsupported uniform value type.",M),S===!0&&(E.boundary=16,E.storage=Math.ceil(E.storage/16)*16),E}function m(M){const S=M.target;S.removeEventListener("dispose",m),s.deleteBuffer(a[S.id]),delete a[S.id],delete r[S.id]}function c(){for(const M in a)s.deleteBuffer(a[M]);a={},r={}}return{bind:o,update:l,dispose:c}}const W5=new Uint16Array([12469,15057,12620,14925,13266,14620,13807,14376,14323,13990,14545,13625,14713,13328,14840,12882,14931,12528,14996,12233,15039,11829,15066,11525,15080,11295,15085,10976,15082,10705,15073,10495,13880,14564,13898,14542,13977,14430,14158,14124,14393,13732,14556,13410,14702,12996,14814,12596,14891,12291,14937,11834,14957,11489,14958,11194,14943,10803,14921,10506,14893,10278,14858,9960,14484,14039,14487,14025,14499,13941,14524,13740,14574,13468,14654,13106,14743,12678,14818,12344,14867,11893,14889,11509,14893,11180,14881,10751,14852,10428,14812,10128,14765,9754,14712,9466,14764,13480,14764,13475,14766,13440,14766,13347,14769,13070,14786,12713,14816,12387,14844,11957,14860,11549,14868,11215,14855,10751,14825,10403,14782,10044,14729,9651,14666,9352,14599,9029,14967,12835,14966,12831,14963,12804,14954,12723,14936,12564,14917,12347,14900,11958,14886,11569,14878,11247,14859,10765,14828,10401,14784,10011,14727,9600,14660,9289,14586,8893,14508,8533,15111,12234,15110,12234,15104,12216,15092,12156,15067,12010,15028,11776,14981,11500,14942,11205,14902,10752,14861,10393,14812,9991,14752,9570,14682,9252,14603,8808,14519,8445,14431,8145,15209,11449,15208,11451,15202,11451,15190,11438,15163,11384,15117,11274,15055,10979,14994,10648,14932,10343,14871,9936,14803,9532,14729,9218,14645,8742,14556,8381,14461,8020,14365,7603,15273,10603,15272,10607,15267,10619,15256,10631,15231,10614,15182,10535,15118,10389,15042,10167,14963,9787,14883,9447,14800,9115,14710,8665,14615,8318,14514,7911,14411,7507,14279,7198,15314,9675,15313,9683,15309,9712,15298,9759,15277,9797,15229,9773,15166,9668,15084,9487,14995,9274,14898,8910,14800,8539,14697,8234,14590,7790,14479,7409,14367,7067,14178,6621,15337,8619,15337,8631,15333,8677,15325,8769,15305,8871,15264,8940,15202,8909,15119,8775,15022,8565,14916,8328,14804,8009,14688,7614,14569,7287,14448,6888,14321,6483,14088,6171,15350,7402,15350,7419,15347,7480,15340,7613,15322,7804,15287,7973,15229,8057,15148,8012,15046,7846,14933,7611,14810,7357,14682,7069,14552,6656,14421,6316,14251,5948,14007,5528,15356,5942,15356,5977,15353,6119,15348,6294,15332,6551,15302,6824,15249,7044,15171,7122,15070,7050,14949,6861,14818,6611,14679,6349,14538,6067,14398,5651,14189,5311,13935,4958,15359,4123,15359,4153,15356,4296,15353,4646,15338,5160,15311,5508,15263,5829,15188,6042,15088,6094,14966,6001,14826,5796,14678,5543,14527,5287,14377,4985,14133,4586,13869,4257,15360,1563,15360,1642,15358,2076,15354,2636,15341,3350,15317,4019,15273,4429,15203,4732,15105,4911,14981,4932,14836,4818,14679,4621,14517,4386,14359,4156,14083,3795,13808,3437,15360,122,15360,137,15358,285,15355,636,15344,1274,15322,2177,15281,2765,15215,3223,15120,3451,14995,3569,14846,3567,14681,3466,14511,3305,14344,3121,14037,2800,13753,2467,15360,0,15360,1,15359,21,15355,89,15346,253,15325,479,15287,796,15225,1148,15133,1492,15008,1749,14856,1882,14685,1886,14506,1783,14324,1608,13996,1398,13702,1183]);let mn=null;function X5(){return mn===null&&(mn=new Uo(W5,16,16,oi,wn),mn.name="DFG_LUT",mn.minFilter=ze,mn.magFilter=ze,mn.wrapS=Cn,mn.wrapT=Cn,mn.generateMipmaps=!1,mn.needsUpdate=!0),mn}class q5{constructor(t={}){const{canvas:e=uo(),context:i=null,depth:a=!0,stencil:r=!1,alpha:o=!1,antialias:l=!1,premultipliedAlpha:h=!0,preserveDrawingBuffer:d=!1,powerPreference:p="default",failIfMajorPerformanceCaveat:T=!1,reversedDepthBuffer:u=!1,outputBufferType:f=qe}=t;this.isWebGLRenderer=!0;let x;if(i!==null){if(typeof WebGLRenderingContext<"u"&&i instanceof WebGLRenderingContext)throw new Error("THREE.WebGLRenderer: WebGL 1 is not supported since r163.");x=i.getContextAttributes().alpha}else x=o;const w=f,m=new Set([z2,O2,B2]),c=new Set([qe,vn,es,Fi,V2,U2]),M=new Uint32Array(4),S=new Int32Array(4),E={textures:[],min:[],max:[],resolution:[]};let A=null,k=null;const Q=[],y=[];let I=null;this.domElement=e,this.debug={checkShaderErrors:!0,diagnostics:{keywords:!1},onShaderError:null},this.autoClear=!0,this.autoClearColor=!0,this.autoClearDepth=!0,this.autoClearStencil=!0,this.sortObjects=!0,this.clippingPlanes=[],this.localClippingEnabled=!1,this.toneMapping=Ln,this.toneMappingExposure=1,this.transmissionResolutionScale=1;const R=this;let H=!1,P=null,z=null,L=null,G=null;this._outputColorSpace=tn;let q=0,O=0,rt=null,W=-1,X=null;const st=new Qe,Mt=new Qe;let Dt=null;const Y=new $t(0);let xt=0,Et=e.width,it=e.height,at=1,bt=null,Zt=null;const kt=new Qe(0,0,Et,it),Nt=new Qe(0,0,Et,it);let Pt=!1;const Rt=new is,zt=new Z2;let ie=!1,ge=!1;const de=new pe,cn=new N,Ee=new Qe,je={background:null,fog:null,environment:null,overrideMaterial:null,isScene:!0};let Ye=!1;function Je(){return rt===null?at:1}let F=i;function Ke(_,D){return e.getContext(_,D)}let me,fe,_t,we,It,Bt,b,g,U,ot,tt,ut,Qt,J,K,mt,C,$,j,ft,ht,pt,Ht;try{const _={alpha:!0,depth:a,stencil:r,antialias:l,premultipliedAlpha:h,preserveDrawingBuffer:d,powerPreference:p,failIfMajorPerformanceCaveat:T};if("setAttribute"in e&&e.setAttribute("data-engine",`three.js r${I2}`),e.addEventListener("webglcontextlost",Ft,!1),e.addEventListener("webglcontextrestored",Xt,!1),e.addEventListener("webglcontextcreationerror",vt,!1),F===null){const D="webgl2";if(F=Ke(D,_),F===null)throw Ke(D)?new Error("THREE.WebGLRenderer: Error creating WebGL context with your selected attributes."):new Error("THREE.WebGLRenderer: Error creating WebGL context.")}qt()}catch(_){throw e.removeEventListener("webglcontextlost",Ft,!1),e.removeEventListener("webglcontextrestored",Xt,!1),e.removeEventListener("webglcontextcreationerror",vt,!1),ae("WebGLRenderer: "+_.message),_}function qt(){me=new J0(F),me.init(),ht=new N5(F,me),fe=new U0(F,me,t,ht),_t=new P5(F,me),fe.reversedDepthBuffer&&u&&_t.buffers.depth.setReversed(!0),z=F.createFramebuffer(),L=F.createFramebuffer(),G=F.createFramebuffer(),we=new t6(F),It=new w5,Bt=new I5(F,me,_t,It,fe,ht,we),b=new Y0(R),g=new nl(F),pt=new N0(F,g),U=new K0(F,g,we,pt),ot=new n6(F,U,g,pt,we),$=new e6(F,fe,Bt),K=new B0(It),tt=new v5(R,b,me,fe,pt,K),ut=new G5(R,It),Qt=new M5,J=new C5(me),C=new I0(R,b,_t,ot,x,h),mt=new F5(R,ot,fe),Ht=new Z5(F,we,fe,_t),j=new V0(F,me,we),ft=new $0(F,me,we),we.programs=tt.programs,R.capabilities=fe,R.extensions=me,R.properties=It,R.renderLists=Qt,R.shadowMap=mt,R.state=_t,R.info=we}w!==qe&&(I=new s6(w,e.width,e.height,l,a,r));const lt=new O5(R,F);this.xr=lt,this.getContext=function(){return F},this.getContextAttributes=function(){return F.getContextAttributes()},this.forceContextLoss=function(){const _=me.get("WEBGL_lose_context");_&&_.loseContext()},this.forceContextRestore=function(){const _=me.get("WEBGL_lose_context");_&&_.restoreContext()},this.getPixelRatio=function(){return at},this.setPixelRatio=function(_){_!==void 0&&(at=_,this.setSize(Et,it,!1))},this.getSize=function(_){return _.set(Et,it)},this.setSize=function(_,D,Z=!0){if(lt.isPresenting){Ut("WebGLRenderer: Can't change size while VR device is presenting.");return}Et=_,it=D,e.width=Math.floor(_*at),e.height=Math.floor(D*at),Z===!0&&(e.style.width=_+"px",e.style.height=D+"px"),I!==null&&I.setSize(e.width,e.height),this.setViewport(0,0,_,D)},this.getDrawingBufferSize=function(_){return _.set(Et*at,it*at).floor()},this.setDrawingBufferSize=function(_,D,Z){Et=_,it=D,at=Z,e.width=Math.floor(_*Z),e.height=Math.floor(D*Z),this.setViewport(0,0,_,D)},this.setEffects=function(_){if(w===qe){ae("WebGLRenderer: setEffects() requires outputBufferType set to HalfFloatType or FloatType.");return}if(_){for(let D=0;D<_.length;D++)if(_[D].isOutputPass===!0){Ut("WebGLRenderer: OutputPass is not needed in setEffects(). Tone mapping and color space conversion are applied automatically.");break}}I.setEffects(_||[])},this.getCurrentViewport=function(_){return _.copy(st)},this.getViewport=function(_){return _.copy(kt)},this.setViewport=function(_,D,Z,V){_.isVector4?kt.set(_.x,_.y,_.z,_.w):kt.set(_,D,Z,V),_t.viewport(st.copy(kt).multiplyScalar(Je()).round())},this.getScissor=function(_){return _.copy(Nt)},this.setScissor=function(_,D,Z,V){_.isVector4?Nt.set(_.x,_.y,_.z,_.w):Nt.set(_,D,Z,V),_t.scissor(Mt.copy(Nt).multiplyScalar(Je()).round())},this.getScissorTest=function(){return Pt},this.setScissorTest=function(_){_t.setScissorTest(Pt=_)},this.setOpaqueSort=function(_){bt=_},this.setTransparentSort=function(_){Zt=_},this.getClearColor=function(_){return _.copy(C.getClearColor())},this.setClearColor=function(){C.setClearColor(...arguments)},this.getClearAlpha=function(){return C.getClearAlpha()},this.setClearAlpha=function(){C.setClearAlpha(...arguments)},this.clear=function(_=!0,D=!0,Z=!0){let V=0;if(_){let B=!1;if(rt!==null){const gt=rt.texture.format;B=m.has(gt)}if(B){const gt=rt.texture.type,St=c.has(gt),Tt=C.getClearColor(),yt=C.getClearAlpha(),Lt=Tt.r,Gt=Tt.g,Yt=Tt.b;St?(M[0]=Lt,M[1]=Gt,M[2]=Yt,M[3]=yt,F.clearBufferuiv(F.COLOR,0,M)):(S[0]=Lt,S[1]=Gt,S[2]=Yt,S[3]=yt,F.clearBufferiv(F.COLOR,0,S))}else V|=F.COLOR_BUFFER_BIT}D&&(V|=F.DEPTH_BUFFER_BIT,this.state.buffers.depth.setMask(!0)),Z&&(V|=F.STENCIL_BUFFER_BIT,this.state.buffers.stencil.setMask(4294967295)),V!==0&&F.clear(V)},this.clearColor=function(){this.clear(!0,!1,!1)},this.clearDepth=function(){this.clear(!1,!0,!1)},this.clearStencil=function(){this.clear(!1,!1,!0)},this.setNodesHandler=function(_){_.setRenderer(this),P=_},this.dispose=function(){e.removeEventListener("webglcontextlost",Ft,!1),e.removeEventListener("webglcontextrestored",Xt,!1),e.removeEventListener("webglcontextcreationerror",vt,!1),C.dispose(),Qt.dispose(),J.dispose(),Bt.dispose(),It.dispose(),b.dispose(),ot.dispose(),U.dispose(),pt.dispose(),Ht.dispose(),tt.dispose(),lt.dispose(),lt.removeEventListener("sessionstart",e1),lt.removeEventListener("sessionend",n1),$n.stop()};function Ft(_){_.preventDefault(),Js("WebGLRenderer: Context Lost."),H=!0}function Xt(){Js("WebGLRenderer: Context Restored."),H=!1;const _=we.autoReset,D=mt.enabled,Z=mt.autoUpdate,V=mt.needsUpdate,B=mt.type;qt(),we.autoReset=_,mt.enabled=D,mt.autoUpdate=Z,mt.needsUpdate=V,mt.type=B}function vt(_){ae("WebGLRenderer: A WebGL context could not be created. Reason: ",_.statusMessage)}function oe(_){const D=_.target;D.removeEventListener("dispose",oe),be(D)}function be(_){Pn(_),It.remove(_)}function Pn(_){const D=It.get(_).programs;D!==void 0&&(D.forEach(function(Z){tt.releaseProgram(Z)}),_.isShaderMaterial&&tt.releaseShaderCache(_))}this.renderBufferDirect=function(_,D,Z,V,B,gt){D===null&&(D=je);const St=B.isMesh&&B.matrixWorld.determinantAffine()<0,Tt=x3(_,D,Z,V,B);_t.setMaterial(V,St);let yt=Z.index,Lt=1;if(V.wireframe===!0){if(yt=U.getWireframeAttribute(Z),yt===void 0)return;Lt=2}const Gt=Z.drawRange,Yt=Z.attributes.position;let At=Gt.start*Lt,Jt=(Gt.start+Gt.count)*Lt;gt!==null&&(At=Math.max(At,gt.start*Lt),Jt=Math.min(Jt,(gt.start+gt.count)*Lt)),yt!==null?(At=Math.max(At,0),Jt=Math.min(Jt,yt.count)):Yt!=null&&(At=Math.max(At,0),Jt=Math.min(Jt,Yt.count));const _e=Jt-At;if(_e<0||_e===1/0)return;pt.setup(B,V,Tt,Z,yt);let ce,he=j;if(yt!==null&&(ce=g.get(yt),he=ft,he.setIndex(ce)),B.isMesh)V.wireframe===!0?(_t.setLineWidth(V.wireframeLinewidth*Je()),he.setMode(F.LINES)):he.setMode(F.TRIANGLES);else if(B.isLine){let De=V.linewidth;De===void 0&&(De=1),_t.setLineWidth(De*Je()),B.isLineSegments?he.setMode(F.LINES):B.isLineLoop?he.setMode(F.LINE_LOOP):he.setMode(F.LINE_STRIP)}else B.isPoints?he.setMode(F.POINTS):B.isSprite&&he.setMode(F.TRIANGLES);if(B.isBatchedMesh)if(me.get("WEBGL_multi_draw"))he.renderMultiDraw(B._multiDrawStarts,B._multiDrawCounts,B._multiDrawCount);else{const De=B._multiDrawStarts,Ct=B._multiDrawCounts,Ve=B._multiDrawCount,re=yt?g.get(yt).bytesPerElement:1,ti=It.get(V).currentProgram.getUniforms();for(let He=0;He<Ve;He++)ti.setValue(F,"_gl_DrawID",He),he.render(De[He]/re,Ct[He])}else if(B.isInstancedMesh)he.renderInstances(At,_e,B.count);else if(Z.isInstancedBufferGeometry){const De=Z._maxInstanceCount!==void 0?Z._maxInstanceCount:1/0,Ct=Math.min(Z.instanceCount,De);he.renderInstances(At,_e,Ct)}else he.render(At,_e)};function t1(_,D,Z,V){P!==null&&_.isNodeMaterial&&P.setObject(V,_),ie===!0&&K.setState(_,Z,!1),_.transparent===!0&&_.side===An&&_.forceSinglePass===!1?(_.side=Ge,_.needsUpdate=!0,Vi(_,D,V),_.side=Yn,_.needsUpdate=!0,Vi(_,D,V),_.side=An):Vi(_,D,V)}this.compile=function(_,D,Z=null){Z===null&&(Z=_),P!==null&&P.renderStart(_,D,Z),k=J.get(Z),k.init(D),y.push(k),Z.traverseVisible(function(B){B.isLight&&B.layers.test(D.layers)&&(k.pushLight(B),B.castShadow&&k.pushShadow(B))}),_!==Z&&_.traverseVisible(function(B){B.isLight&&B.layers.test(D.layers)&&(k.pushLight(B),B.castShadow&&k.pushShadow(B))}),k.setupLights(),P!==null&&P.updateLights(k.state.lightsArray),ge=this.localClippingEnabled,ie=K.init(this.clippingPlanes,ge),ie===!0&&K.setGlobalState(this.clippingPlanes,D),P!==null&&mt.render(k.state.shadowsArray,Z,D);const V=new Set;return _.traverse(function(B){if(!(B.isMesh||B.isPoints||B.isLine||B.isSprite))return;const gt=B.material;if(gt)if(Array.isArray(gt))for(let St=0;St<gt.length;St++){const Tt=gt[St];t1(Tt,Z,D,B),V.add(Tt)}else t1(gt,Z,D,B),V.add(gt)}),k=y.pop(),P!==null&&P.renderEnd(),V},this.compileAsync=function(_,D,Z=null){const V=this.compile(_,D,Z);return new Promise(B=>{function gt(){if(V.forEach(function(St){const yt=It.get(St).currentProgram;(yt===void 0||yt.isReady())&&V.delete(St)}),V.size===0){B(_);return}setTimeout(gt,10)}me.get("KHR_parallel_shader_compile")!==null?gt():setTimeout(gt,10)})};let ca=null;function Q3(_){ca&&ca(_)}function e1(){$n.stop()}function n1(){$n.start()}const $n=new e3;$n.setAnimationLoop(Q3),typeof self<"u"&&$n.setContext(self),this.setAnimationLoop=function(_){ca=_,lt.setAnimationLoop(_),_===null?$n.stop():$n.start()},lt.addEventListener("sessionstart",e1),lt.addEventListener("sessionend",n1),this.render=function(_,D){if(D!==void 0&&D.isCamera!==!0){ae("WebGLRenderer.render: camera is not an instance of THREE.Camera.");return}if(H===!0)return;P!==null&&P.renderStart(_,D);const Z=lt.enabled===!0&&lt.isPresenting===!0,V=I!==null&&(rt===null||Z)&&I.begin(R,rt);if(_.matrixWorldAutoUpdate===!0&&_.updateMatrixWorld(),D.parent===null&&D.matrixWorldAutoUpdate===!0&&D.updateMatrixWorld(),lt.enabled===!0&&lt.isPresenting===!0&&(I===null||I.isCompositing()===!1)&&(lt.cameraAutoUpdate===!0&&lt.updateCamera(D),D=lt.getCamera()),_.isScene===!0&&_.onBeforeRender(R,_,D,rt),k=J.get(_,y.length),k.init(D),k.state.textureUnits=Bt.getTextureUnits(),y.push(k),de.multiplyMatrices(D.projectionMatrix,D.matrixWorldInverse),D.isArrayCamera?zt.setFromArrayCamera(D):Rt.setFromProjectionMatrix(de,ln,D.reversedDepth),ge=this.localClippingEnabled,ie=K.init(this.clippingPlanes,ge),A=Qt.get(_,Q.length),A.init(),Q.push(A),this.info.render.frame++,lt.enabled===!0&&lt.isPresenting===!0){const St=R.xr.getDepthSensingMesh();St!==null&&ua(St,D,-1/0,R.sortObjects)}ua(_,D,0,R.sortObjects),A.finish(),P!==null&&P.updateLights(k.state.lightsArray),R.sortObjects===!0&&A.sort(bt,Zt),Ye=lt.enabled===!1||lt.isPresenting===!1||lt.hasDepthSensing()===!1,Ye&&C.addToRenderList(A,_),this.info.autoReset===!0&&this.info.reset(),ie===!0&&K.beginShadows();const B=k.state.shadowsArray;if(mt.render(B,_,D),ie===!0&&K.endShadows(),(V&&I.hasRenderPass())===!1){const St=A.opaque,Tt=A.transmissive;if(k.setupLights(),D.isArrayCamera){const yt=D.cameras;if(Tt.length>0)for(let Lt=0,Gt=yt.length;Lt<Gt;Lt++){const Yt=yt[Lt];s1(St,Tt,_,Yt)}Ye&&C.render(_);for(let Lt=0,Gt=yt.length;Lt<Gt;Lt++){const Yt=yt[Lt];i1(A,_,Yt,Yt.viewport)}}else Tt.length>0&&s1(St,Tt,_,D),Ye&&C.render(_),i1(A,_,D)}rt!==null&&O===0&&(Bt.updateMultisampleRenderTarget(rt),Bt.updateRenderTargetMipmap(rt)),V&&I.end(R),_.isScene===!0&&_.onAfterRender(R,_,D),pt.resetDefaultState(),W=-1,X=null,y.pop(),y.length>0?(k=y[y.length-1],Bt.setTextureUnits(k.state.textureUnits),ie===!0&&K.setGlobalState(R.clippingPlanes,k.state.camera)):k=null,Q.pop(),Q.length>0?A=Q[Q.length-1]:A=null,P!==null&&P.renderEnd()};function ua(_,D,Z,V){if(_.visible===!1)return;if(_.layers.test(D.layers)){if(_.isGroup)Z=_.renderOrder;else if(_.isLOD)_.autoUpdate===!0&&_.update(D);else if(_.isLight)k.pushLight(_),_.castShadow&&k.pushShadow(_);else if(_.isSprite){const St=D.isArrayCamera?zt:Rt;if(!_.frustumCulled||_.intersectsFrustum(St)){V&&Ee.setFromMatrixPosition(_.matrixWorld).applyMatrix4(de);const Tt=ot.update(_),yt=_.material;yt.visible&&A.push(_,Tt,yt,Z,Ee.z,null,D)}}else if(_.isMesh||_.isLine||_.isPoints){const St=D.isArrayCamera?zt:Rt;if(!_.frustumCulled||_.intersectsFrustum(St)){const Tt=ot.update(_),yt=_.material;if(V&&(_.boundingSphere!==void 0?(_.boundingSphere===null&&_.computeBoundingSphere(),Ee.copy(_.boundingSphere.center)):(Tt.boundingSphere===null&&Tt.computeBoundingSphere(),Ee.copy(Tt.boundingSphere.center)),Ee.applyMatrix4(_.matrixWorld).applyMatrix4(de)),Array.isArray(yt)){const Lt=Tt.groups;for(let Gt=0,Yt=Lt.length;Gt<Yt;Gt++){const At=Lt[Gt],Jt=yt[At.materialIndex];Jt&&Jt.visible&&A.push(_,Tt,Jt,Z,Ee.z,At,D)}}else yt.visible&&A.push(_,Tt,yt,Z,Ee.z,null,D)}}}const gt=_.children;for(let St=0,Tt=gt.length;St<Tt;St++)ua(gt[St],D,Z,V)}function i1(_,D,Z,V){const{opaque:B,transmissive:gt,transparent:St}=_;k.setupLightsView(Z),ie===!0&&K.setGlobalState(R.clippingPlanes,Z),V&&_t.viewport(st.copy(V)),B.length>0&&ls(B,D,Z),gt.length>0&&ls(gt,D,Z),St.length>0&&ls(St,D,Z),_t.buffers.depth.setTest(!0),_t.buffers.depth.setMask(!0),_t.buffers.color.setMask(!0),_t.setPolygonOffset(!1)}function s1(_,D,Z,V){if((Z.isScene===!0?Z.overrideMaterial:null)!==null)return;if(k.state.transmissionRenderTarget[V.id]===void 0){const At=me.has("EXT_color_buffer_half_float")||me.has("EXT_color_buffer_float");k.state.transmissionRenderTarget[V.id]=new xn(1,1,{generateMipmaps:!0,type:At?wn:qe,minFilter:Xn,samples:Math.max(4,fe.samples),stencilBuffer:r,resolveDepthBuffer:!1,resolveStencilBuffer:!1,storeMultisampledDepthBuffer:!1,storeMultisampledStencilBuffer:!1,colorSpace:ee.workingColorSpace})}const gt=k.state.transmissionRenderTarget[V.id],St=V.viewport||st;gt.setSize(St.z*R.transmissionResolutionScale,St.w*R.transmissionResolutionScale);const Tt=R.getRenderTarget(),yt=R.getActiveCubeFace(),Lt=R.getActiveMipmapLevel();R.setRenderTarget(gt),R.getClearColor(Y),xt=R.getClearAlpha(),xt<1&&R.setClearColor(16777215,.5),R.clear(),Ye&&C.render(Z);const Gt=R.toneMapping;R.toneMapping=Ln;const Yt=V.viewport;if(V.viewport!==void 0&&(V.viewport=void 0),k.setupLightsView(V),ie===!0&&K.setGlobalState(R.clippingPlanes,V),ls(_,Z,V),Bt.updateMultisampleRenderTarget(gt),Bt.updateRenderTargetMipmap(gt),me.has("WEBGL_multisampled_render_to_texture")===!1){let At=!1;for(let Jt=0,_e=D.length;Jt<_e;Jt++){const ce=D[Jt],{object:he,geometry:De,material:Ct,group:Ve}=ce;if(Ct.side===An&&he.layers.test(V.layers)){const re=Ct.side;Ct.side=Ge,Ct.needsUpdate=!0,a1(he,Z,V,De,Ct,Ve),Ct.side=re,Ct.needsUpdate=!0,At=!0}}At===!0&&(Bt.updateMultisampleRenderTarget(gt),Bt.updateRenderTargetMipmap(gt))}R.setRenderTarget(Tt,yt,Lt),R.setClearColor(Y,xt),Yt!==void 0&&(V.viewport=Yt),R.toneMapping=Gt}function ls(_,D,Z){const V=D.isScene===!0?D.overrideMaterial:null;for(let B=0,gt=_.length;B<gt;B++){const St=_[B],{object:Tt,geometry:yt,group:Lt}=St;let Gt=St.material;Gt.allowOverride===!0&&V!==null&&(Gt=V),Tt.layers.test(Z.layers)&&a1(Tt,D,Z,yt,Gt,Lt)}}function a1(_,D,Z,V,B,gt){P!==null&&B.isNodeMaterial&&P.setObject(_,B),_.onBeforeRender(R,D,Z,V,B,gt),_.modelViewMatrix.multiplyMatrices(Z.matrixWorldInverse,_.matrixWorld),_.normalMatrix.getNormalMatrix(_.modelViewMatrix),B.onBeforeRender(R,D,Z,V,_,gt),B.transparent===!0&&B.side===An&&B.forceSinglePass===!1?(B.side=Ge,B.needsUpdate=!0,R.renderBufferDirect(Z,D,V,B,_,gt),B.side=Yn,B.needsUpdate=!0,R.renderBufferDirect(Z,D,V,B,_,gt),B.side=An):R.renderBufferDirect(Z,D,V,B,_,gt),_.onAfterRender(R,D,Z,V,B,gt)}function r1(_){let D=0;for(const Z of _)Z.texture!==null&&D++;return D}function Vi(_,D,Z){D.isScene!==!0&&(D=je);const V=It.get(_),B=k.state.lights,gt=k.state.shadowsArray,St=B.state.version,Tt=tt.getParameters(_,B.state,gt,D,Z,k.state.lightProbeGridArray),yt=tt.getProgramCacheKey(Tt);let Lt=V.programs;V.environment=_.isMeshStandardMaterial||_.isMeshLambertMaterial||_.isMeshPhongMaterial?D.environment:null,V.fog=D.fog;const Gt=_.isMeshStandardMaterial||_.isMeshLambertMaterial&&!_.envMap||_.isMeshPhongMaterial&&!_.envMap;V.envMap=b.get(_.envMap||V.environment,Gt),V.envMapRotation=V.environment!==null&&_.envMap===null?D.environmentRotation:_.envMapRotation,Lt===void 0&&(_.addEventListener("dispose",oe),Lt=new Map,V.programs=Lt,V.programVariants=new Map);let Yt=Lt.get(yt);if(Yt!==void 0){if(V.currentProgram===Yt&&V.lightsStateVersion===St)return l1(_,Tt),Yt}else Tt.uniforms=tt.getUniforms(_),P!==null&&_.isNodeMaterial&&P.build(_,Z,Tt),_.onBeforeCompile(Tt,R),Yt=tt.acquireProgram(Tt,yt),Lt.set(yt,Yt),V.uniforms=Tt.uniforms;const At=V.uniforms;return(!_.isShaderMaterial&&!_.isRawShaderMaterial||_.clipping===!0)&&(At.clippingPlanes=K.uniform),l1(_,Tt),V.needsLights=v3(_),V.lightsStateVersion=St,V.needsLights&&(At.ambientLightColor.value=B.state.ambient,At.lightProbe.value=B.state.probe,At.sunLights.value=B.state.sun,At.sunLightShadows.value=B.state.sunShadow,At.directionalLights.value=B.state.directional,At.directionalLightShadows.value=B.state.directionalShadow,At.spotLights.value=B.state.spot,At.spotLightShadows.value=B.state.spotShadow,At.rectAreaLights.value=B.state.rectArea,At.ltc_1.value=B.state.rectAreaLTC1,At.ltc_2.value=B.state.rectAreaLTC2,At.pointLights.value=B.state.point,At.pointLightShadows.value=B.state.pointShadow,At.hemisphereLights.value=B.state.hemi,At.sunShadowMatrix.value=B.state.sunShadowMatrix,At.sunShadowCascade.value=B.state.sunShadowCascade,At.directionalShadowMatrix.value=B.state.directionalShadowMatrix,At.spotLightMatrix.value=B.state.spotLightMatrix,At.spotLightMap.value=B.state.spotLightMap,At.pointShadowMatrix.value=B.state.pointShadowMatrix),V.numLightProbeGrids=r1(k.state.lightProbeGridArray),V.currentProgram=Yt,V.uniformsList=null,Yt}function g3(_,D,Z,V,B){const gt=It.get(_),St=gt.currentProgram.id+","+V+","+B;let Tt=gt.programVariants.get(St);return Tt===void 0?(Tt=Vi(_,D,Z),gt.programVariants.set(St,Tt)):(gt.currentProgram=Tt,gt.uniformsList=null,gt.outputColorSpace=V,gt.toneMapping=B),Tt}function o1(_){if(_.uniformsList===null){const D=_.currentProgram.getUniforms();_.uniformsList=Zs.seqWithValue(D.seq,_.uniforms)}return _.uniformsList}function l1(_,D){const Z=It.get(_);Z.outputColorSpace=D.outputColorSpace,Z.batching=D.batching,Z.batchingColor=D.batchingColor,Z.instancing=D.instancing,Z.instancingColor=D.instancingColor,Z.instancingMorph=D.instancingMorph,Z.skinning=D.skinning,Z.morphTargets=D.morphTargets,Z.morphNormals=D.morphNormals,Z.morphColors=D.morphColors,Z.morphTargetsCount=D.morphTargetsCount,Z.numClippingPlanes=D.numClippingPlanes,Z.numIntersection=D.numClipIntersection,Z.vertexAlphas=D.vertexAlphas,Z.vertexTangents=D.vertexTangents,Z.toneMapping=D.toneMapping}function x3(_,D,Z,V,B){D.isScene!==!0&&(D=je),Bt.resetTextureUnits();const gt=D.fog,St=V.isMeshStandardMaterial||V.isMeshLambertMaterial||V.isMeshPhongMaterial?D.environment:null,Tt=rt===null?R.outputColorSpace:rt.isXRRenderTarget===!0?rt.texture.colorSpace:ee.workingColorSpace,yt=V.isMeshStandardMaterial||V.isMeshLambertMaterial&&!V.envMap||V.isMeshPhongMaterial&&!V.envMap,Lt=b.get(V.envMap||St,yt),Gt=V.vertexColors===!0&&!!Z.attributes.color&&Z.attributes.color.itemSize===4,Yt=!!Z.attributes.tangent&&(!!V.normalMap||V.anisotropy>0),At=!!Z.morphAttributes.position,Jt=!!Z.morphAttributes.normal,_e=!!Z.morphAttributes.color;let ce=Ln;V.toneMapped&&(rt===null||rt.isXRRenderTarget===!0)&&(ce=R.toneMapping);const he=Z.morphAttributes.position||Z.morphAttributes.normal||Z.morphAttributes.color,De=he!==void 0?he.length:0,Ct=It.get(V),Ve=k.state.lights;if(ie===!0&&(ge===!0||_!==X)){const Te=_===X&&V.id===W;K.setState(V,_,Te)}let re=!1,ti=!1;V.version===Ct.__version?Ct.needsLights&&Ct.lightsStateVersion!==Ve.state.version||B.isBatchedMesh&&Ct.batching===!1||!B.isBatchedMesh&&Ct.batching===!0||B.isBatchedMesh&&Ct.batchingColor===!0&&B._colorsTexture===null||B.isBatchedMesh&&Ct.batchingColor===!1&&B._colorsTexture!==null||B.isInstancedMesh&&Ct.instancing===!1||!B.isInstancedMesh&&Ct.instancing===!0||B.isSkinnedMesh&&Ct.skinning===!1||!B.isSkinnedMesh&&Ct.skinning===!0||B.isInstancedMesh&&Ct.instancingColor===!0&&B.instanceColor===null||B.isInstancedMesh&&Ct.instancingColor===!1&&B.instanceColor!==null||B.isInstancedMesh&&Ct.instancingMorph===!0&&B.morphTexture===null||B.isInstancedMesh&&Ct.instancingMorph===!1&&B.morphTexture!==null||Ct.envMap!==Lt||V.fog===!0&&Ct.fog!==gt||Ct.numClippingPlanes!==void 0&&(Ct.numClippingPlanes!==K.numPlanes||Ct.numIntersection!==K.numIntersection)||Ct.vertexAlphas!==Gt||Ct.vertexTangents!==Yt||Ct.morphTargets!==At||Ct.morphNormals!==Jt||Ct.morphColors!==_e||Ct.morphTargetsCount!==De||Ct.numLightProbeGrids!==r1(k.state.lightProbeGridArray)?re=!0:(Ct.outputColorSpace!==Tt||Ct.toneMapping!==ce)&&(ti=!0):(re=!0,Ct.__version=V.version);let He=Ct.currentProgram;(re===!0||ti===!0)&&(He=ti===!0?g3(V,D,B,Tt,ce):Vi(V,D,B),P&&V.isNodeMaterial&&P.onUpdateProgram(V,He,Ct));let ds=!1,In=!1,ei=!1;const se=He.getUniforms(),Le=Ct.uniforms;if(_t.useProgram(He.program)&&(ds=!0,In=!0,ei=!0),V.id!==W&&(W=V.id,In=!0),ds||X!==_){_t.buffers.depth.getReversed()&&_.reversedDepth!==!0&&(_._reversedDepth=!0,_.updateProjectionMatrix()),se.setValue(F,"projectionMatrix",_.projectionMatrix),se.setValue(F,"viewMatrix",_.matrixWorldInverse);const ke=se.map.cameraPosition;ke!==void 0&&ke.setValue(F,cn.setFromMatrixPosition(_.matrixWorld)),fe.logarithmicDepthBuffer&&se.setValue(F,"logDepthBufFC",2/(Math.log(_.far+1)/Math.LN2)),(V.isMeshPhongMaterial||V.isMeshToonMaterial||V.isMeshLambertMaterial||V.isMeshBasicMaterial||V.isMeshStandardMaterial||V.isShaderMaterial)&&se.setValue(F,"isOrthographic",_.isOrthographicCamera===!0),X!==_&&(X=_,In=!0,ei=!0)}if(Ct.needsLights&&(Ve.state.sunShadowMap.length>0&&se.setValue(F,"sunShadowMap",Ve.state.sunShadowMap,Bt),Ve.state.directionalShadowMap.length>0&&se.setValue(F,"directionalShadowMap",Ve.state.directionalShadowMap,Bt),Ve.state.spotShadowMap.length>0&&se.setValue(F,"spotShadowMap",Ve.state.spotShadowMap,Bt),Ve.state.pointShadowMap.length>0&&se.setValue(F,"pointShadowMap",Ve.state.pointShadowMap,Bt)),B.isSkinnedMesh){se.setOptional(F,B,"bindMatrix"),se.setOptional(F,B,"bindMatrixInverse");const Te=B.skeleton;Te&&(Te.boneTexture===null&&Te.computeBoneTexture(),se.setValue(F,"boneTexture",Te.boneTexture,Bt))}B.isBatchedMesh&&(se.setOptional(F,B,"batchingTexture"),se.setValue(F,"batchingTexture",B._matricesTexture,Bt),se.setOptional(F,B,"batchingIdTexture"),se.setValue(F,"batchingIdTexture",B._indirectTexture,Bt),se.setOptional(F,B,"batchingColorTexture"),B._colorsTexture!==null&&se.setValue(F,"batchingColorTexture",B._colorsTexture,Bt));const nn=Z.morphAttributes;if((nn.position!==void 0||nn.normal!==void 0||nn.color!==void 0)&&$.update(B,Z,He),(In||Ct.receiveShadow!==B.receiveShadow)&&(Ct.receiveShadow=B.receiveShadow,se.setValue(F,"receiveShadow",B.receiveShadow)),(V.isMeshStandardMaterial||V.isMeshLambertMaterial||V.isMeshPhongMaterial)&&V.envMap===null&&D.environment!==null&&(Le.envMapIntensity.value=D.environmentIntensity),Le.dfgLUT!==void 0&&(Le.dfgLUT.value=X5()),In){if(se.setValue(F,"toneMappingExposure",R.toneMappingExposure),Ct.needsLights&&_3(Le,ei),gt&&V.fog===!0&&ut.refreshFogUniforms(Le,gt),ut.refreshMaterialUniforms(Le,V,at,it,k.state.transmissionRenderTarget[_.id]),Ct.needsLights&&Ct.numLightProbeGrids>0){const Te=E;let ke=0;for(const yn of k.state.lightProbeGridArray)yn.texture!==null&&(Te.textures[ke]=yn.texture,Te.min[ke]=yn.boundingBox.min,Te.max[ke]=yn.boundingBox.max,Te.resolution[ke]=yn.resolution,ke++);for(const yn in Te)Te[yn].length=ke;Le.probesSH.value=Te.textures,Le.probesMin.value=Te.min,Le.probesMax.value=Te.max,Le.probesResolution.value=Te.resolution}Zs.upload(F,o1(Ct),Le,Bt)}if(V.isShaderMaterial&&V.uniformsNeedUpdate===!0&&(Zs.upload(F,o1(Ct),Le,Bt),V.uniformsNeedUpdate=!1),V.isSpriteMaterial&&se.setValue(F,"center",B.center),se.setValue(F,"modelViewMatrix",B.modelViewMatrix),se.setValue(F,"normalMatrix",B.normalMatrix),se.setValue(F,"modelMatrix",B.matrixWorld),V.uniformsGroups!==void 0){const Te=V.uniformsGroups;for(let ke=0,yn=Te.length;ke<yn;ke++){const h1=Te[ke];Ht.update(h1,He),Ht.bind(h1,He)}}return He}function _3(_,D){_.ambientLightColor.needsUpdate=D,_.lightProbe.needsUpdate=D,_.sunLights.needsUpdate=D,_.sunLightShadows.needsUpdate=D,_.directionalLights.needsUpdate=D,_.directionalLightShadows.needsUpdate=D,_.pointLights.needsUpdate=D,_.pointLightShadows.needsUpdate=D,_.spotLights.needsUpdate=D,_.spotLightShadows.needsUpdate=D,_.rectAreaLights.needsUpdate=D,_.hemisphereLights.needsUpdate=D}function v3(_){return _.isMeshLambertMaterial||_.isMeshToonMaterial||_.isMeshPhongMaterial||_.isMeshStandardMaterial||_.isShadowMaterial||_.isShaderMaterial&&_.lights===!0}this.getActiveCubeFace=function(){return q},this.getActiveMipmapLevel=function(){return O},this.getRenderTarget=function(){return rt},this.setRenderTargetTextures=function(_,D,Z){const V=It.get(_);V.__autoAllocateDepthBuffer=_.resolveDepthBuffer===!1,V.__autoAllocateDepthBuffer===!1&&(V.__useRenderToTexture=!1),It.get(_.texture).__webglTexture=D,It.get(_.depthTexture).__webglTexture=V.__autoAllocateDepthBuffer?void 0:Z,V.__hasExternalTextures=!0},this.setRenderTargetFramebuffer=function(_,D){const Z=It.get(_);Z.__webglFramebuffer=D,Z.__useDefaultFramebuffer=D===void 0},this.setRenderTarget=function(_,D=0,Z=0){rt=_,q=D,O=Z;let V=null,B=!1,gt=!1;if(_){const Tt=It.get(_);if(Tt.__useDefaultFramebuffer!==void 0){_t.bindFramebuffer(F.FRAMEBUFFER,Tt.__webglFramebuffer),st.copy(_.viewport),Mt.copy(_.scissor),Dt=_.scissorTest,_t.viewport(st),_t.scissor(Mt),_t.setScissorTest(Dt),W=-1;return}else if(Tt.__webglFramebuffer===void 0)Bt.setupRenderTarget(_);else if(Tt.__hasExternalTextures)Bt.rebindTextures(_,It.get(_.texture).__webglTexture,It.get(_.depthTexture).__webglTexture);else if(_.depthBuffer){const Gt=_.depthTexture;if(Tt.__boundDepthTexture!==Gt){if(Gt!==null&&It.has(Gt)&&(_.width!==Gt.image.width||_.height!==Gt.image.height))throw new Error("THREE.WebGLRenderer: Attached DepthTexture is initialized to the incorrect size.");Bt.setupDepthRenderbuffer(_)}}const yt=_.texture;(yt.isData3DTexture||yt.isDataArrayTexture||yt.isCompressedArrayTexture)&&(gt=!0);const Lt=It.get(_).__webglFramebuffer;_.isWebGLCubeRenderTarget?(Array.isArray(Lt[D])?V=Lt[D][Z]:V=Lt[D],B=!0):_.samples>0&&Bt.useMultisampledRTT(_)===!1?V=It.get(_).__webglMultisampledFramebuffer:Array.isArray(Lt)?V=Lt[Z]:V=Lt,st.copy(_.viewport),Mt.copy(_.scissor),Dt=_.scissorTest}else st.copy(kt).multiplyScalar(at).floor(),Mt.copy(Nt).multiplyScalar(at).floor(),Dt=Pt;if(Z!==0&&(V=z),_t.bindFramebuffer(F.FRAMEBUFFER,V)&&_t.drawBuffers(_,V),_t.viewport(st),_t.scissor(Mt),_t.setScissorTest(Dt),B){const Tt=It.get(_.texture);F.framebufferTexture2D(F.FRAMEBUFFER,F.COLOR_ATTACHMENT0,F.TEXTURE_CUBE_MAP_POSITIVE_X+D,Tt.__webglTexture,Z)}else if(gt){const Tt=D;for(let yt=0;yt<_.textures.length;yt++){const Lt=It.get(_.textures[yt]);F.framebufferTextureLayer(F.FRAMEBUFFER,F.COLOR_ATTACHMENT0+yt,Lt.__webglTexture,Z,Tt)}}else if(_!==null&&Z!==0){const Tt=It.get(_.texture);F.framebufferTexture2D(F.FRAMEBUFFER,F.COLOR_ATTACHMENT0,F.TEXTURE_2D,Tt.__webglTexture,Z)}W=-1};function d1(_){const D=It.get(_);return(D.__readFormat!==_.format||D.__readType!==_.type)&&(D.__readFormat=_.format,D.__readType=_.type,D.__formatReadable=fe.textureFormatReadable(_.format),D.__typeReadable=fe.textureTypeReadable(_.type)),D}this.readRenderTargetPixels=function(_,D,Z,V,B,gt,St,Tt=0){if(!(_&&_.isWebGLRenderTarget)){ae("WebGLRenderer.readRenderTargetPixels: renderTarget is not THREE.WebGLRenderTarget.");return}let yt=It.get(_).__webglFramebuffer;if(_.isWebGLCubeRenderTarget&&St!==void 0&&(yt=yt[St],Array.isArray(yt)&&(yt=yt[0])),yt){_t.bindFramebuffer(F.FRAMEBUFFER,yt);try{const Lt=_.textures[Tt],Gt=Lt.format,Yt=Lt.type;_.textures.length>1&&F.readBuffer(F.COLOR_ATTACHMENT0+Tt);const At=d1(Lt);if(At.__formatReadable===!1){ae("WebGLRenderer.readRenderTargetPixels: renderTarget is not in RGBA or implementation defined format.");return}if(At.__typeReadable===!1){ae("WebGLRenderer.readRenderTargetPixels: renderTarget is not in UnsignedByteType or implementation defined type.");return}D>=0&&D<=_.width-V&&Z>=0&&Z<=_.height-B&&F.readPixels(D,Z,V,B,ht.convert(Gt),ht.convert(Yt),gt)}finally{const Lt=rt!==null?It.get(rt).__webglFramebuffer:null;_t.bindFramebuffer(F.FRAMEBUFFER,Lt)}}},this.readRenderTargetPixelsAsync=async function(_,D,Z,V,B,gt,St,Tt=0){if(!(_&&_.isWebGLRenderTarget))throw new Error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not THREE.WebGLRenderTarget.");let yt=It.get(_).__webglFramebuffer;if(_.isWebGLCubeRenderTarget&&St!==void 0&&(yt=yt[St],Array.isArray(yt)&&(yt=yt[0])),yt)if(D>=0&&D<=_.width-V&&Z>=0&&Z<=_.height-B){_t.bindFramebuffer(F.FRAMEBUFFER,yt);const Lt=_.textures[Tt],Gt=Lt.format,Yt=Lt.type;_.textures.length>1&&F.readBuffer(F.COLOR_ATTACHMENT0+Tt);const At=d1(Lt);if(At.__formatReadable===!1)throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: renderTarget is not in RGBA or implementation defined format.");if(At.__typeReadable===!1)throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: renderTarget is not in UnsignedByteType or implementation defined type.");const Jt=F.createBuffer();F.bindBuffer(F.PIXEL_PACK_BUFFER,Jt),F.bufferData(F.PIXEL_PACK_BUFFER,gt.byteLength,F.STREAM_READ),F.readPixels(D,Z,V,B,ht.convert(Gt),ht.convert(Yt),0),F.bindBuffer(F.PIXEL_PACK_BUFFER,null);const _e=rt!==null?It.get(rt).__webglFramebuffer:null;_t.bindFramebuffer(F.FRAMEBUFFER,_e);const ce=F.fenceSync(F.SYNC_GPU_COMMANDS_COMPLETE,0);return F.flush(),await po(F,ce,4),F.bindBuffer(F.PIXEL_PACK_BUFFER,Jt),F.getBufferSubData(F.PIXEL_PACK_BUFFER,0,gt),F.bindBuffer(F.PIXEL_PACK_BUFFER,null),F.deleteBuffer(Jt),F.deleteSync(ce),gt}else throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: requested read bounds are out of range.")},this.copyFramebufferToTexture=function(_,D=null,Z=0){const V=Math.pow(2,-Z),B=Math.floor(_.image.width*V),gt=Math.floor(_.image.height*V),St=D!==null?D.x:0,Tt=D!==null?D.y:0;Bt.setTexture2D(_,0),F.copyTexSubImage2D(F.TEXTURE_2D,Z,0,0,St,Tt,B,gt),_t.unbindTexture()},this.copyTextureToTexture=function(_,D,Z=null,V=null,B=0,gt=0){let St,Tt,yt,Lt,Gt,Yt,At,Jt,_e;const ce=_.isCompressedTexture?_.mipmaps[gt]:_.image;if(Z!==null)St=Z.max.x-Z.min.x,Tt=Z.max.y-Z.min.y,yt=Z.isBox3?Z.max.z-Z.min.z:1,Lt=Z.min.x,Gt=Z.min.y,Yt=Z.isBox3?Z.min.z:0;else{const se=Math.pow(2,-B);St=Math.floor(ce.width*se),Tt=Math.floor(ce.height*se),_.isDataArrayTexture?yt=ce.depth:_.isData3DTexture?yt=Math.floor(ce.depth*se):yt=1,Lt=0,Gt=0,Yt=0}V!==null?(At=V.x,Jt=V.y,_e=V.z):(At=0,Jt=0,_e=0);const he=ht.convert(D.format),De=ht.convert(D.type);let Ct;D.isData3DTexture?(Bt.setTexture3D(D,0),Ct=F.TEXTURE_3D):D.isDataArrayTexture||D.isCompressedArrayTexture?(Bt.setTexture2DArray(D,0),Ct=F.TEXTURE_2D_ARRAY):(Bt.setTexture2D(D,0),Ct=F.TEXTURE_2D),_t.activeTexture(F.TEXTURE0),_t.pixelStorei(F.UNPACK_FLIP_Y_WEBGL,D.flipY),_t.pixelStorei(F.UNPACK_PREMULTIPLY_ALPHA_WEBGL,D.premultiplyAlpha),_t.pixelStorei(F.UNPACK_ALIGNMENT,D.unpackAlignment);const Ve=_t.getParameter(F.UNPACK_ROW_LENGTH),re=_t.getParameter(F.UNPACK_IMAGE_HEIGHT),ti=_t.getParameter(F.UNPACK_SKIP_PIXELS),He=_t.getParameter(F.UNPACK_SKIP_ROWS),ds=_t.getParameter(F.UNPACK_SKIP_IMAGES);_t.pixelStorei(F.UNPACK_ROW_LENGTH,ce.width),_t.pixelStorei(F.UNPACK_IMAGE_HEIGHT,ce.height),_t.pixelStorei(F.UNPACK_SKIP_PIXELS,Lt),_t.pixelStorei(F.UNPACK_SKIP_ROWS,Gt),_t.pixelStorei(F.UNPACK_SKIP_IMAGES,Yt);const In=_.isDataArrayTexture||_.isData3DTexture,ei=D.isDataArrayTexture||D.isData3DTexture;if(_.isDepthTexture){const se=It.get(_),Le=It.get(D),nn=It.get(se.__renderTarget),Te=It.get(Le.__renderTarget);_t.bindFramebuffer(F.READ_FRAMEBUFFER,nn.__webglFramebuffer),_t.bindFramebuffer(F.DRAW_FRAMEBUFFER,Te.__webglFramebuffer);for(let ke=0;ke<yt;ke++)In&&(F.framebufferTextureLayer(F.READ_FRAMEBUFFER,F.COLOR_ATTACHMENT0,It.get(_).__webglTexture,B,Yt+ke),F.framebufferTextureLayer(F.DRAW_FRAMEBUFFER,F.COLOR_ATTACHMENT0,It.get(D).__webglTexture,gt,_e+ke)),F.blitFramebuffer(Lt,Gt,Lt+St,Gt+Tt,At,Jt,At+St,Jt+Tt,F.DEPTH_BUFFER_BIT,F.NEAREST);_t.bindFramebuffer(F.READ_FRAMEBUFFER,null),_t.bindFramebuffer(F.DRAW_FRAMEBUFFER,null)}else if(B!==0||_.isRenderTargetTexture||It.has(_)){const se=It.get(_),Le=It.get(D);_t.bindFramebuffer(F.READ_FRAMEBUFFER,L),_t.bindFramebuffer(F.DRAW_FRAMEBUFFER,G);for(let nn=0;nn<yt;nn++)In?F.framebufferTextureLayer(F.READ_FRAMEBUFFER,F.COLOR_ATTACHMENT0,se.__webglTexture,B,Yt+nn):F.framebufferTexture2D(F.READ_FRAMEBUFFER,F.COLOR_ATTACHMENT0,F.TEXTURE_2D,se.__webglTexture,B),ei?F.framebufferTextureLayer(F.DRAW_FRAMEBUFFER,F.COLOR_ATTACHMENT0,Le.__webglTexture,gt,_e+nn):F.framebufferTexture2D(F.DRAW_FRAMEBUFFER,F.COLOR_ATTACHMENT0,F.TEXTURE_2D,Le.__webglTexture,gt),B!==0?F.blitFramebuffer(Lt,Gt,Lt+St,Gt+Tt,At,Jt,At+St,Jt+Tt,F.COLOR_BUFFER_BIT,F.NEAREST):ei?F.copyTexSubImage3D(Ct,gt,At,Jt,_e+nn,Lt,Gt,St,Tt):F.copyTexSubImage2D(Ct,gt,At,Jt,Lt,Gt,St,Tt);_t.bindFramebuffer(F.READ_FRAMEBUFFER,null),_t.bindFramebuffer(F.DRAW_FRAMEBUFFER,null)}else ei?_.isDataTexture||_.isData3DTexture?F.texSubImage3D(Ct,gt,At,Jt,_e,St,Tt,yt,he,De,ce.data):D.isCompressedArrayTexture?F.compressedTexSubImage3D(Ct,gt,At,Jt,_e,St,Tt,yt,he,ce.data):F.texSubImage3D(Ct,gt,At,Jt,_e,St,Tt,yt,he,De,ce):_.isDataTexture?F.texSubImage2D(F.TEXTURE_2D,gt,At,Jt,St,Tt,he,De,ce.data):_.isCompressedTexture?F.compressedTexSubImage2D(F.TEXTURE_2D,gt,At,Jt,ce.width,ce.height,he,ce.data):F.texSubImage2D(F.TEXTURE_2D,gt,At,Jt,St,Tt,he,De,ce);_t.pixelStorei(F.UNPACK_ROW_LENGTH,Ve),_t.pixelStorei(F.UNPACK_IMAGE_HEIGHT,re),_t.pixelStorei(F.UNPACK_SKIP_PIXELS,ti),_t.pixelStorei(F.UNPACK_SKIP_ROWS,He),_t.pixelStorei(F.UNPACK_SKIP_IMAGES,ds),gt===0&&D.generateMipmaps===!0&&D.mipmapsAutoUpdate===!0&&F.generateMipmap(Ct),_t.unbindTexture()},this.initRenderTarget=function(_){It.get(_).__webglFramebuffer===void 0&&Bt.setupRenderTarget(_)},this.initTexture=function(_){_.isCubeTexture?Bt.setTextureCube(_,0):_.isData3DTexture?Bt.setTexture3D(_,0):_.isDataArrayTexture||_.isCompressedArrayTexture?Bt.setTexture2DArray(_,0):Bt.setTexture2D(_,0),_t.unbindTexture()},this.resetState=function(){q=0,O=0,rt=null,_t.reset(),pt.reset()},typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("observe",{detail:this}))}get coordinateSystem(){return ln}get outputColorSpace(){return this._outputColorSpace}set outputColorSpace(t){this._outputColorSpace=t;const e=this.getContext();e.drawingBufferColorSpace=ee._getDrawingBufferColorSpace(t),e.unpackColorSpace=ee._getUnpackColorSpace()}}var j5=di('<div class="bloch svelte-cee836" role="img"></div>');function q2(s,t){Fn(t,!0);let e=Oe(t,"ghost",3,null),i=Oe(t,"sweep",3,0),a=Oe(t,"label",3,""),r,o,l,h,d,p,T,u=0,f;const x=[];let w=.9,m=.5;const c=3.4;let M=!1,S=0,E=0;const A=1;let k;function Q(it){if(!r)return it;k||(k=document.createElement("span"),k.style.display="none"),k.style.color="",k.style.color=it,r.appendChild(k);const at=getComputedStyle(k).color;return r.removeChild(k),at||it}function y(it){return new $t(Q(it))}const I=[];let R;function H(it,at){const bt=()=>it.color.copy(y(at));return bt(),I.push(bt),it}function P(it){return x.push(it),it}function z(it,at,bt){const Zt=[];for(let Rt=0;Rt<=96;Rt++){const zt=Rt/96*Math.PI*2,ie=Math.cos(zt),ge=Math.sin(zt);it==="xy"?Zt.push(new N(ie,ge,0)):it==="xz"?Zt.push(new N(ie,0,ge)):Zt.push(new N(0,ie,ge))}const Nt=P(new Ze().setFromPoints(Zt)),Pt=P(H(new Gs({transparent:!0,opacity:bt}),at));return new za(Nt,Pt)}function L(it,at,bt){const Zt=new ri,kt=1.32,Nt=new N(it[0],it[1],it[2]),Pt=P(new Ze().setFromPoints([Nt.clone().multiplyScalar(-kt),Nt.clone().multiplyScalar(kt)])),Rt=P(H(new Gs({transparent:!0,opacity:.55}),at));return Zt.add(new za(Pt,Rt)),Zt.add(G(bt,at,Nt.clone().multiplyScalar(kt+.18))),Zt}function G(it,at,bt){const Zt=document.createElement("canvas");Zt.width=128,Zt.height=128;const kt=P(new Oo(Zt)),Nt=()=>{const zt=Zt.getContext("2d");zt&&(zt.clearRect(0,0,128,128),zt.fillStyle=Q(at),zt.font="bold 64px ui-monospace, monospace",zt.textAlign="center",zt.textBaseline="middle",zt.fillText(it,64,64)),kt.needsUpdate=!0};Nt(),I.push(Nt);const Pt=P(new Gr({map:kt,transparent:!0,depthWrite:!1})),Rt=new No(Pt);return Rt.position.copy(bt),Rt.scale.set(.34,.34,.34),Rt}function q(it,at){const bt=new ri,Zt=P(new ra(.022,.022,1,16)),kt=P(H(new Ga({roughness:.4,metalness:.1}),it)),Nt=new dn(Zt,kt);Nt.position.y=.5,bt.add(Nt);const Pt=P(new W2(.072,.18,20)),Rt=P(H(new Ga({roughness:.35,metalness:.1}),at)),zt=new dn(Pt,Rt);return zt.position.y=1,bt.add(zt),bt.userData.shaft=Nt,bt.userData.head=zt,bt}function O(it,at){const bt=Math.hypot(at[0],at[1],at[2]),Zt=new N(at[0],at[1],at[2]);if(bt<1e-6){it.visible=!1;return}it.visible=!0;const kt=Zt.clone().normalize(),Nt=new ui().setFromUnitVectors(new N(0,1,0),kt);it.quaternion.copy(Nt);const Pt=it.userData.shaft,Rt=it.userData.head,zt=.18,ie=Math.max(.001,bt-zt);Pt.scale.y=ie,Pt.position.y=ie/2,Rt.position.y=ie+zt/2}function rt(){h&&(m=Math.max(-1.45,Math.min(1.45,m)),h.position.set(c*Math.cos(m)*Math.cos(w),c*Math.sin(m),c*Math.cos(m)*Math.sin(w)),h.up.set(0,1,0),h.lookAt(0,0,0))}function W(){if(!o||!h||!r)return;const it=r.clientWidth,at=r.clientHeight;it===0||at===0||(o.setSize(it,at,!1),h.aspect=it/at,h.updateProjectionMatrix())}function X(it){M=!0,S=it.clientX,E=it.clientY,r.setPointerCapture(it.pointerId)}function st(it){M&&(w-=(it.clientX-S)*.008,m+=(it.clientY-E)*.008,S=it.clientX,E=it.clientY,rt())}function Mt(it){M=!1,r.hasPointerCapture(it.pointerId)&&r.releasePointerCapture(it.pointerId)}w3(()=>{l=new Co,h=new on(42,1,.1,100),rt(),o=new q5({antialias:!0,alpha:!0}),o.setPixelRatio(Math.min(window.devicePixelRatio||1,2)),r.appendChild(o.domElement),o.domElement.style.display="block",o.domElement.style.width="100%",o.domElement.style.height="100%";const it=new $o(16777215,.85);l.add(it);const at=new Ko(16777215,.7);at.position.set(2,3,2),l.add(at);const bt=P(new ea(A,48,32)),Zt=P(H(new Ga({transparent:!0,opacity:.08,roughness:.6,metalness:0,side:Yn}),Kt.accent));l.add(new dn(bt,Zt));const kt=P(new ea(A*1.001,24,16)),Nt=P(H(new Xr({wireframe:!0,transparent:!0,opacity:.16}),Kt.line));l.add(new dn(kt,Nt));const Pt=new ri;l.add(Pt),Pt.add(z("xz",Kt.line,.32)),Pt.add(z("xy",Kt.line,.16)),Pt.add(z("yz",Kt.line,.16)),Pt.add(L([0,1,0],Kt.fg,"|0⟩")),Pt.add(L([0,-1,0],Kt.muted,"|1⟩")),Pt.add(L([1,0,0],Kt.x,"x")),Pt.add(L([0,0,1],Kt.z,"y"));const Rt=P(new Ze);Rt.setAttribute("position",new _n(new Float32Array(3*65),3));const zt=P(H(new Gs({transparent:!0,opacity:.9}),Kt.accent2));T=new za(Rt,zt),Pt.add(T),p=q(Kt.muted,Kt.muted),Pt.add(p),d=q(Kt.accent,Kt.accent2),Pt.add(d),Y(),f=new ResizeObserver(()=>W()),f.observe(r),W();const ie=()=>{u=requestAnimationFrame(ie),o&&l&&h&&o.render(l,h)};u=requestAnimationFrame(ie),R=new MutationObserver(()=>{for(const ge of I)ge()}),R.observe(document.documentElement,{attributes:!0,attributeFilter:["class"]})});function Dt(it){return[it[0],it[2],it[1]]}function Y(){!d||!p||(O(d,Dt(t.vec)),e()?(p.visible=!0,O(p,Dt(e()))):p.visible=!1,xt())}function xt(){if(!T)return;const it=e();if(!it||Math.abs(i())<.001){T.visible=!1;return}T.visible=!0;const at=64,bt=new Float32Array((at+1)*3),Zt=Math.hypot(it[0],it[1]),kt=it[2],Nt=Math.atan2(it[1],it[0]),Pt=Math.max(Zt,.001);for(let zt=0;zt<=at;zt++){const ie=Nt+zt/at*i(),ge=[Pt*Math.cos(ie)*.99,Pt*Math.sin(ie)*.99,kt*.99],de=Dt(ge);bt[zt*3]=de[0],bt[zt*3+1]=de[1],bt[zt*3+2]=de[2]}const Rt=T.geometry.getAttribute("position");Rt&&Rt.count===at+1?(Rt.copyArray(bt),Rt.needsUpdate=!0):T.geometry.setAttribute("position",new _n(bt,3))}y3(()=>{t.vec,e(),i(),Y()}),M3(()=>{var it;cancelAnimationFrame(u),f==null||f.disconnect(),R==null||R.disconnect();for(const at of x)try{at.dispose()}catch{}o&&(o.dispose(),(it=o.forceContextLoss)==null||it.call(o),o.domElement.parentNode&&o.domElement.parentNode.removeChild(o.domElement)),o=void 0,l=void 0,h=void 0});var Et=j5();E3(Et,it=>r=it,()=>r),jn(()=>ue(Et,"aria-label",a()||"Bloch sphere")),Gn("pointerdown",Et,X),Gn("pointermove",Et,st),Gn("pointerup",Et,Mt),b3("pointerleave",Et,Mt),Dn(s,Et),Hn()}ur(["pointerdown","pointermove","pointerup"]);var Y5=di('<label class="rng svelte-lgmut1"><span class="row svelte-lgmut1"><span class="lbl svelte-lgmut1"> </span> <span class="val mono svelte-lgmut1"> </span></span> <input type="range" class="svelte-lgmut1"/></label>');function os(s,t){Fn(t,!0);let e=Oe(t,"value",15,0),i=Oe(t,"min",3,0),a=Oe(t,"max",3,1),r=Oe(t,"step",3,.01),o=Oe(t,"label",3,"");const l=xe(()=>t.format?t.format(e()):`${e()}`);var h=Y5(),d=te(h),p=te(d),T=hn(p,!0),u=Vt(p,2),f=hn(u,!0),x=Vt(d,2);jn(()=>{Ae(T,o()),Ae(f,ct(l)),ue(x,"min",i()),ue(x,"max",a()),ue(x,"step",r())}),k3(x,e),Dn(s,h),Hn()}function J5(s,t){return[s[0][0]*t[0]+s[0][1]*t[1]+s[0][2]*t[2],s[1][0]*t[0]+s[1][1]*t[1]+s[1][2]*t[2],s[2][0]*t[0]+s[2][1]*t[1]+s[2][2]*t[2]]}const K5={X:[[1,0,0],[0,-1,0],[0,0,-1]],Z:[[-1,0,0],[0,-1,0],[0,0,1]],H:[[0,0,1],[0,-1,0],[1,0,0]],S:[[0,-1,0],[1,0,0],[0,0,1]]};function $5(s,t){return J5(K5[s],t)}function u3(s,t){const e=Math.cos(s),i=Math.sin(s);return[e*t[0]-i*t[1],i*t[0]+e*t[1],t[2]]}function td(s,t){const e=Math.sqrt(Math.max(0,1-s));return[e*t[0],e*t[1],s+(1-s)*t[2]]}function ed(s){return Math.hypot(s[0],s[1],s[2])}var nd=di(`<div class="panel svelte-pdft74"><div class="stage svelte-pdft74"><!></div> <div class="controls svelte-pdft74"><div class="btnrow svelte-pdft74"><button class="svelte-pdft74">X</button> <button class="svelte-pdft74">Z</button> <button class="svelte-pdft74">H</button> <button class="svelte-pdft74">S</button> <button class="ghost svelte-pdft74">reset</button></div> <!> <p class="hint svelte-pdft74">A <em>tiny</em> θ looks harmless. But the same miscalibration fires every round: apply it
      repeatedly and the arrow sweeps all the way around. Coherent errors accumulate in the <strong>amplitude</strong>, not the probability.</p></div></div>`);function id(s,t){Fn(t,!0);const e=A=>`${A.toFixed(2)} rad`;let i=Di(S3([1,0,0])),a=Di(.9);const r=xe(()=>u3(ct(a),ct(i)));function o(A){Wn(i,$5(A,ct(i)),!0)}function l(){Wn(i,[1,0,0],!0),Wn(a,.9)}var h=nd(),d=te(h),p=te(d);{let A=xe(()=>ct(a)!==0?ct(i):null);q2(p,{get vec(){return ct(r)},get ghost(){return ct(A)},get sweep(){return ct(a)},label:"interactive Bloch sphere"})}var T=Vt(d,2),u=te(T),f=te(u),x=Vt(f,2),w=Vt(x,2),m=Vt(w,2),c=Vt(m,2),M=Vt(u,2);os(M,{min:0,max:2*Math.PI,step:.01,label:"coherent RZ(θ)",format:e,get value(){return ct(a)},set value(A){Wn(a,A,!0)}});var S=Vt(M,2),E=Vt(te(S),3);jn(()=>{Tn(f,`--bc:${Kt.x}`),Tn(x,`--bc:${Kt.z}`),Tn(w,`--bc:${Kt.accent}`),Tn(m,`--bc:${Kt.accent2}`),Tn(E,`color:${Kt.accent2}`)}),Gn("click",f,()=>o("X")),Gn("click",x,()=>o("Z")),Gn("click",w,()=>o("H")),Gn("click",m,()=>o("S")),Gn("click",c,l),Dn(s,h),Hn()}ur(["click"]);function j2(s,t){Fn(t,!0);let e=Oe(t,"marker",3,null),i=Oe(t,"xlabel",3,""),a=Oe(t,"ylabel",3,""),r=Oe(t,"height",3,180);function o(h,d){if(h.length===0)return null;if(d<=h[0][0])return h[0][1];for(let p=1;p<h.length;p++)if(d<=h[p][0]){const[T,u]=h[p-1],[f,x]=h[p],w=(d-T)/(f-T||1);return u+w*(x-u)}return h[h.length-1][1]}const l=xe(()=>{const h=e(),d=t.series,p=t.xmin,T=t.xmax;return u=>{if(h===null||h<p||h>T)return;const{ctx:f,x,y:w,bbox:m,color:c,pxr:M}=u,S=x(h);f.save(),f.beginPath(),f.setLineDash([4*M,4*M]),f.strokeStyle=c(Kt.muted),f.lineWidth=1*M,f.globalAlpha=.7,f.moveTo(S,m.top),f.lineTo(S,m.top+m.height),f.stroke(),f.globalAlpha=1,f.setLineDash([]);for(const E of d){const A=o(E.pts,h);A!==null&&(f.beginPath(),f.arc(S,w(A),3*M,0,Math.PI*2),f.fillStyle=c(E.color),f.fill(),f.lineWidth=1*M,f.strokeStyle="rgba(0,0,0,0.35)",f.stroke())}f.restore()}});{let h=xe(()=>[t.xmin,t.xmax]),d=xe(()=>[t.ymin,t.ymax]);L3(s,{get series(){return t.series},get xRange(){return ct(h)},get yRange(){return ct(d)},get xLabel(){return i()},get yLabel(){return a()},get height(){return r()},get annotate(){return ct(l)}})}Hn()}var sd=di('<div class="plotwrap svelte-1x5k03h"><!> <!></div>');function ad(s,t){Fn(t,!0);const e=Math.PI,i=d=>`${d.toFixed(2)} rad`,a=(()=>{const d=[],p=[];for(let T=0;T<=60;T++){const u=T/60*(e/2),f=Math.sin(u),x=Math.sin(u/2)**2*2;d.push([u,f]),p.push([u,Math.min(1,x)])}return[{pts:d,color:Kt.accent2,label:"coherent (amplitude ∝ θ)"},{pts:p,color:Kt.muted,label:"Pauli approx (prob ∝ θ²)",dash:!0}]})();let r=Di(.5);var o=sd(),l=te(o);j2(l,{get series(){return a},xmin:0,xmax:e/2,ymin:0,ymax:1,get marker(){return ct(r)},xlabel:"rotation angle θ",ylabel:"error size",height:170});var h=Vt(l,2);os(h,{min:0,max:e/2,step:.01,label:"θ",format:i,get value(){return ct(r)},set value(d){Wn(r,d,!0)}}),Dn(s,o),Hn()}var rd=pr('<g><rect rx="0.6" stroke-width="0.3" class="bar svelte-vairlw"></rect><text class="lbl mono svelte-vairlw" text-anchor="middle"> </text><text class="val mono svelte-vairlw" text-anchor="middle"> </text></g>'),od=pr('<svg class="bars svelte-vairlw" preserveAspectRatio="none" role="img" aria-label="branch weights"><line stroke-width="0.4"></line><line stroke-width="0.25" stroke-dasharray="1 1.4"></line><!></svg>');function p3(s,t){Fn(t,!0);let e=Oe(t,"max",3,1),i=Oe(t,"height",3,220);const a=100,r=6,o=xe(()=>i()*.52),l=xe(()=>ct(o)-18),h=xe(()=>i()-ct(o)-22),d=xe(()=>(a-2*r)/t.branches.length),p=xe(()=>ct(d)*.52);function T(S){return r+ct(d)*(S+.5)}function u(S){return S>=0?ct(o)-S/e()*ct(l):ct(o)}function f(S){const E=S>=0?S/e()*ct(l):-S/e()*ct(h);return Math.max(.4,E)}function x(S){return S<-1e-9?Kt.bad:Kt.accent}var w=od(),m=te(w);ue(m,"x1",r),ue(m,"x2",a-r);var c=Vt(m);ue(c,"x1",r),ue(c,"x2",a-r);var M=Vt(c);A3(M,19,()=>t.branches,S=>S.label,(S,E,A)=>{var k=rd(),Q=te(k),y=Vt(Q),I=hn(y,!0),R=Vt(y),H=hn(R);jn((P,z,L,G,q,O,rt,W,X,st)=>{ue(Q,"x",P),ue(Q,"y",z),ue(Q,"width",ct(p)),ue(Q,"height",L),ue(Q,"fill",G),ue(Q,"stroke",q),ue(y,"x",O),ue(y,"y",i()-6),Ae(I,ct(E).label),ue(R,"x",rt),ue(R,"y",W),ue(R,"fill",X),Ae(H,`${ct(E).weight>=0?"+":"−"}${st??""}`)},[()=>T(ct(A))-ct(p)/2,()=>u(ct(E).weight),()=>f(ct(E).weight),()=>c1(x(ct(E).weight),.82),()=>x(ct(E).weight),()=>T(ct(A)),()=>T(ct(A)),()=>ct(E).weight>=0?u(ct(E).weight)-2.2:u(ct(E).weight)+f(ct(E).weight)+5,()=>x(ct(E).weight),()=>Math.abs(ct(E).weight).toFixed(2)]),Dn(S,k)}),jn(S=>{ue(w,"viewBox",`0 0 100 ${i()??""}`),ue(m,"y1",ct(o)),ue(m,"y2",ct(o)),ue(m,"stroke",Kt.lineStrong),ue(c,"y1",ct(o)-ct(l)),ue(c,"y2",ct(o)-ct(l)),ue(c,"stroke",S)},[()=>c1(Kt.line,.5)]),Dn(s,w),Hn()}function m3(s){const t=Math.cos(s),e=Math.sin(s),i=(1-t-e)/4;return[{label:"I",weight:i+t},{label:"Z",weight:i},{label:"S",weight:i+e},{label:"S†",weight:i}]}function f3(s){const t=Math.sqrt(Math.max(0,1-s)),e=(1-s+t)/2,i=(1-s-t)/2;return[{label:"I",weight:e},{label:"Z",weight:i},{label:"R",weight:s}]}function T3(s){return s.reduce((t,e)=>t+e.weight,0)}function ha(s){return s.reduce((t,e)=>t+Math.abs(e.weight),0)}function cr(s){return ha(m3(s))}function ld(s){return ha(f3(s))}var dd=di('<div class="panel svelte-ic37bs"><div class="stage small svelte-ic37bs"><!></div> <div class="controls svelte-ic37bs"><!> <!> <div class="ledger mono svelte-ic37bs"><span>w<sub>I</sub> </span> <span>w<sub>Z</sub> </span> <span>w<sub>S</sub> </span> <span>w<sub>S†</sub> </span></div> <div class="totals svelte-ic37bs"><span>Σ w = <strong> </strong> (always 1)</span> <span>Σ |w| = γ = <strong> </strong></span></div></div></div>');function hd(s,t){Fn(t,!0);const e=X=>`${X.toFixed(2)} rad`,i=X=>(X>=0?"+":"−")+Math.abs(X).toFixed(3);let a=Di(.6);const r=xe(()=>m3(ct(a))),o=xe(()=>T3(ct(r))),l=xe(()=>ha(ct(r))),h=xe(()=>ct(r).some(X=>X.weight<0)),d=[1,0,0],p=xe(()=>u3(ct(a),d));var T=dd(),u=te(T),f=te(u);q2(f,{get vec(){return ct(p)},get ghost(){return d},get sweep(){return ct(a)},label:"RZ rotation on the Bloch sphere"});var x=Vt(u,2),w=te(x);p3(w,{get branches(){return ct(r)},max:1.2,height:210});var m=Vt(w,2);os(m,{min:0,max:2*Math.PI,step:.01,label:"rotation angle θ",format:e,get value(){return ct(a)},set value(X){Wn(a,X,!0)}});var c=Vt(m,2),M=te(c),S=Vt(te(M),2),E=Vt(M,2);let A;var k=Vt(te(E),2),Q=Vt(E,2);let y;var I=Vt(te(Q),2),R=Vt(Q,2);let H;var P=Vt(te(R),2),z=Vt(c,2),L=te(z),G=Vt(te(L)),q=hn(G,!0),O=Vt(L,2),rt=Vt(te(O)),W=hn(rt,!0);jn((X,st,Mt,Dt,Y,xt)=>{Ae(S,` = ${X??""}`),A=pa(E,1,"svelte-ic37bs",null,A,{neg:ct(r)[1].weight<0}),Ae(k,` = ${st??""}`),y=pa(Q,1,"svelte-ic37bs",null,y,{neg:ct(r)[2].weight<0}),Ae(I,` = ${Mt??""}`),H=pa(R,1,"svelte-ic37bs",null,H,{neg:ct(r)[3].weight<0}),Ae(P,` = ${Dt??""}`),Tn(G,`color:${Kt.ok}`),Ae(q,Y),Tn(rt,`color:${(ct(h)?Kt.bad:Kt.fg)??""}`),Ae(W,xt)},[()=>i(ct(r)[0].weight),()=>i(ct(r)[1].weight),()=>i(ct(r)[2].weight),()=>i(ct(r)[3].weight),()=>ct(o).toFixed(3),()=>ct(l).toFixed(3)]),Dn(s,T),Hn()}var cd=di('<div class="plotwrap svelte-1u5jidi"><div class="gauge svelte-1u5jidi"><span class="gnum mono svelte-1u5jidi"> </span> <span class="gsub svelte-1u5jidi"> </span></div> <!> <!></div>');function ud(s,t){Fn(t,!0);const e=Math.PI,i=w=>`${w.toFixed(2)} rad`;let a=Di(.6);const r=xe(()=>cr(ct(a))),o=(()=>{const w=[];for(let m=0;m<=80;m++){const c=m/80*2*e;w.push([c,cr(c)])}return[{pts:w,color:Kt.accent,label:"γ(θ)"}]})();var l=cd(),h=te(l),d=te(h),p=hn(d),T=Vt(d,2),u=hn(T),f=Vt(h,2);j2(f,{get series(){return o},xmin:0,xmax:2*e,ymin:1,ymax:2.2,get marker(){return ct(a)},xlabel:"rotation angle θ",ylabel:"γ",height:160});var x=Vt(f,2);os(x,{min:0,max:2*e,step:.01,label:"rotation angle θ",format:i,get value(){return ct(a)},set value(w){Wn(a,w,!0)}}),jn((w,m)=>{Tn(d,`color:${(ct(r)>1.001?Kt.accent:Kt.ok)??""}`),Ae(p,`γ = ${w??""}`),Ae(u,`at θ = ${m??""} rad`)},[()=>ct(r).toFixed(3),()=>ct(a).toFixed(2)]),Dn(s,l),Hn()}var pd=di('<div class="panel svelte-d9lkws"><div class="stage small svelte-d9lkws"><!></div> <div class="controls svelte-d9lkws"><!> <!> <div class="ledger mono svelte-d9lkws"><span>q<sub>I</sub> </span> <span class="neg svelte-d9lkws">q<sub>Z</sub> </span> <span>q<sub>R</sub> </span></div> <div class="totals svelte-d9lkws"><span>Σ q = <strong> </strong></span> <span>γ = <strong> </strong></span> <span>|r| = <strong> </strong> (state purity)</span></div></div></div> <div class="plotwrap gammawrap svelte-d9lkws"><!></div>',1);function md(s,t){Fn(t,!0);const e=X=>(X>=0?"+":"−")+Math.abs(X).toFixed(3);let i=Di(.3);const a=xe(()=>f3(ct(i))),r=xe(()=>T3(ct(a))),o=xe(()=>ha(ct(a))),l=[1,0,0],h=xe(()=>td(ct(i),l)),d=(()=>{const X=[],st=[];for(let Mt=0;Mt<=80;Mt++){const Dt=Mt/80;X.push([Dt,ld(Dt)]),st.push([Dt,1+Dt/2])}return[{pts:X,color:Kt.accent,label:"γ exact"},{pts:st,color:Kt.muted,label:"1 + p/2",dash:!0}]})();var p=pd(),T=C3(p),u=te(T),f=te(u);q2(f,{get vec(){return ct(h)},label:"amplitude damping on the Bloch sphere"});var x=Vt(u,2),w=te(x);p3(w,{get branches(){return ct(a)},max:1,height:200});var m=Vt(w,2);os(m,{min:0,max:.99,step:.01,label:"loss probability p",format:X=>X.toFixed(2),get value(){return ct(i)},set value(X){Wn(i,X,!0)}});var c=Vt(m,2),M=te(c),S=Vt(te(M),2),E=Vt(M,2),A=Vt(te(E),2),k=Vt(E,2),Q=Vt(te(k),2),y=Vt(c,2),I=te(y),R=Vt(te(I)),H=hn(R,!0),P=Vt(I,2),z=Vt(te(P)),L=hn(z,!0),G=Vt(P,2),q=Vt(te(G)),O=hn(q,!0),rt=Vt(T,2),W=te(rt);j2(W,{get series(){return d},xmin:0,xmax:1,ymin:1,ymax:1.8,get marker(){return ct(i)},xlabel:"loss probability p",ylabel:"γ",height:150}),jn((X,st,Mt,Dt,Y,xt)=>{Ae(S,` = ${X??""}`),Ae(A,` = ${st??""}`),Ae(Q,` = ${Mt??""}`),Tn(R,`color:${Kt.ok}`),Ae(H,Dt),Tn(z,`color:${Kt.accent}`),Ae(L,Y),Ae(O,xt)},[()=>e(ct(a)[0].weight),()=>e(ct(a)[1].weight),()=>e(ct(a)[2].weight),()=>ct(r).toFixed(3),()=>ct(o).toFixed(3),()=>ed(ct(h)).toFixed(3)]),Dn(s,p),Hn()}const fd={id:"simulate-coherent-noise",tabindex:"-1"},Td={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Qd={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"0"},xmlns:"http://www.w3.org/2000/svg",width:"1.928ex",height:"1.545ex",role:"img",focusable:"false",viewBox:"0 -683 852 683","aria-hidden":"true"},gd={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},xd={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"0"},xmlns:"http://www.w3.org/2000/svg",width:"1.726ex",height:"1.545ex",role:"img",focusable:"false",viewBox:"0 -683 763 683","aria-hidden":"true"},_d={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},vd={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"0"},xmlns:"http://www.w3.org/2000/svg",width:"1.636ex",height:"1.545ex",role:"img",focusable:"false",viewBox:"0 -683 723 683","aria-hidden":"true"},wd={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},yd={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.025ex"},xmlns:"http://www.w3.org/2000/svg",width:"6.59ex",height:"2.046ex",role:"img",focusable:"false",viewBox:"0 -893.3 2912.9 904.3","aria-hidden":"true"},Md={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Ed={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.64ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1167 1000","aria-hidden":"true"},bd={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},kd={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.64ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1167 1000","aria-hidden":"true"},Sd={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Ad={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.439ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.138ex",height:"1.439ex",role:"img",focusable:"false",viewBox:"0 -442 503 636","aria-hidden":"true"},Cd={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Ld={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.64ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1167 1000","aria-hidden":"true"},Rd={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Dd={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.64ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1167 1000","aria-hidden":"true"},Hd={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Fd={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"3.269ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1445 1000","aria-hidden":"true"},Pd={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Id={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"4.05ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1790 1000","aria-hidden":"true"},Nd={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Vd={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"5.883ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 2600.2 1000","aria-hidden":"true"},Ud={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Bd={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"3.269ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1445 1000","aria-hidden":"true"},Od={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},zd={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"4.05ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1790 1000","aria-hidden":"true"},Gd={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Zd={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.64ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1167 1000","aria-hidden":"true"},Wd={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Xd={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.64ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1167 1000","aria-hidden":"true"},qd={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},jd={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.982ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1318 1000","aria-hidden":"true"},Yd={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Jd={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"5.883ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 2600.2 1000","aria-hidden":"true"},Kd={class:"info custom-block"},$d={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},th={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.048ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.717ex",height:"1.593ex",role:"img",focusable:"false",viewBox:"0 -683 759 704","aria-hidden":"true"},eh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},nh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.048ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.778ex",height:"1.643ex",role:"img",focusable:"false",viewBox:"0 -705 1228 726","aria-hidden":"true"},ih={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},sh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.023ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.061ex",height:"1.618ex",role:"img",focusable:"false",viewBox:"0 -705 469 715","aria-hidden":"true"},ah={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},rh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.025ex"},xmlns:"http://www.w3.org/2000/svg",width:"8.295ex",height:"1.62ex",role:"img",focusable:"false",viewBox:"0 -705 3666.2 716","aria-hidden":"true"},oh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},lh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.023ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.061ex",height:"1.618ex",role:"img",focusable:"false",viewBox:"0 -705 469 715","aria-hidden":"true"},dh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},hh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"16.178ex",height:"2.527ex",role:"img",focusable:"false",viewBox:"0 -867 7150.7 1117","aria-hidden":"true"},ch={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},uh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.025ex"},xmlns:"http://www.w3.org/2000/svg",width:"3.45ex",height:"1.62ex",role:"img",focusable:"false",viewBox:"0 -705 1524.8 716","aria-hidden":"true"},ph={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},mh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.025ex"},xmlns:"http://www.w3.org/2000/svg",width:"4.437ex",height:"1.912ex",role:"img",focusable:"false",viewBox:"0 -833.9 1961.3 844.9","aria-hidden":"true"},fh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Th={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.023ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.061ex",height:"1.618ex",role:"img",focusable:"false",viewBox:"0 -705 469 715","aria-hidden":"true"},Qh={class:"warning custom-block"},gh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},xh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.025ex"},xmlns:"http://www.w3.org/2000/svg",width:"3.45ex",height:"1.62ex",role:"img",focusable:"false",viewBox:"0 -705 1524.8 716","aria-hidden":"true"},_h={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},vh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.025ex"},xmlns:"http://www.w3.org/2000/svg",width:"4.437ex",height:"1.912ex",role:"img",focusable:"false",viewBox:"0 -833.9 1961.3 844.9","aria-hidden":"true"},wh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},yh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"15.445ex",height:"2.587ex",role:"img",focusable:"false",viewBox:"0 -893.3 6826.9 1143.3","aria-hidden":"true"},Mh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Eh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"0"},xmlns:"http://www.w3.org/2000/svg",width:"1.14ex",height:"1.545ex",role:"img",focusable:"false",viewBox:"0 -683 504 683","aria-hidden":"true"},bh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},kh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"0"},xmlns:"http://www.w3.org/2000/svg",width:"1.636ex",height:"1.545ex",role:"img",focusable:"false",viewBox:"0 -683 723 683","aria-hidden":"true"},Sh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Ah={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.05ex"},xmlns:"http://www.w3.org/2000/svg",width:"5.01ex",height:"1.649ex",role:"img",focusable:"false",viewBox:"0 -707 2214.6 729","aria-hidden":"true"},Ch={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Lh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.05ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.459ex",height:"1.645ex",role:"img",focusable:"false",viewBox:"0 -705 645 727","aria-hidden":"true"},Rh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Dh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.05ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.474ex",height:"1.999ex",role:"img",focusable:"false",viewBox:"0 -861.5 1093.6 883.5","aria-hidden":"true"},Hh={tabindex:"0",class:"MathJax",jax:"SVG",display:"true",style:{direction:"ltr",display:"block","text-align":"center",margin:"1em 0",position:"relative"}},Fh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-2.75ex"},xmlns:"http://www.w3.org/2000/svg",width:"45.657ex",height:"4.899ex",role:"img",focusable:"false",viewBox:"0 -950 20180.4 2165.5","aria-hidden":"true"},Ph={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Ih={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.357ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.641ex",height:"1.359ex",role:"img",focusable:"false",viewBox:"0 -443 1167.4 600.8","aria-hidden":"true"},Nh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Vh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.186ex"},xmlns:"http://www.w3.org/2000/svg",width:"8.462ex",height:"1.781ex",role:"img",focusable:"false",viewBox:"0 -705 3740.2 787","aria-hidden":"true"},Uh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Bh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.186ex"},xmlns:"http://www.w3.org/2000/svg",width:"8.295ex",height:"1.781ex",role:"img",focusable:"false",viewBox:"0 -705 3666.2 787","aria-hidden":"true"},Oh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},zh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.781ex"},xmlns:"http://www.w3.org/2000/svg",width:"10.025ex",height:"2.746ex",role:"img",focusable:"false",viewBox:"0 -868.9 4431.2 1213.9","aria-hidden":"true"},Gh={tabindex:"0",class:"MathJax",jax:"SVG",display:"true",style:{direction:"ltr",display:"block","text-align":"center",margin:"1em 0",position:"relative"}},Zh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.495ex"},xmlns:"http://www.w3.org/2000/svg",width:"47.172ex",height:"2.09ex",role:"img",focusable:"false",viewBox:"0 -705 20850.1 923.8","aria-hidden":"true"},Wh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Xh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.439ex"},xmlns:"http://www.w3.org/2000/svg",width:"14.132ex",height:"2.034ex",role:"img",focusable:"false",viewBox:"0 -705 6246.4 899","aria-hidden":"true"},qh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},jh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.023ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.061ex",height:"1.618ex",role:"img",focusable:"false",viewBox:"0 -705 469 715","aria-hidden":"true"},Yh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Jh={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.339ex"},xmlns:"http://www.w3.org/2000/svg",width:"3.268ex",height:"1.885ex",role:"img",focusable:"false",viewBox:"0 -683 1444.5 833","aria-hidden":"true"},Kh={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},$h={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"0"},xmlns:"http://www.w3.org/2000/svg",width:"2.009ex",height:"1.545ex",role:"img",focusable:"false",viewBox:"0 -683 888 683","aria-hidden":"true"},t7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},e7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.339ex"},xmlns:"http://www.w3.org/2000/svg",width:"14.12ex",height:"1.885ex",role:"img",focusable:"false",viewBox:"0 -683 6241.2 833","aria-hidden":"true"},n7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},i7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.357ex"},xmlns:"http://www.w3.org/2000/svg",width:"6.789ex",height:"1.864ex",role:"img",focusable:"false",viewBox:"0 -666 3001 823.8","aria-hidden":"true"},s7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},a7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.357ex"},xmlns:"http://www.w3.org/2000/svg",width:"6.789ex",height:"1.864ex",role:"img",focusable:"false",viewBox:"0 -666 3001 823.8","aria-hidden":"true"},r7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},o7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.982ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1318 1000","aria-hidden":"true"},l7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},d7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"3.269ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1445 1000","aria-hidden":"true"},h7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},c7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.186ex"},xmlns:"http://www.w3.org/2000/svg",width:"5.209ex",height:"1.781ex",role:"img",focusable:"false",viewBox:"0 -705 2302.6 787","aria-hidden":"true"},u7={class:"details custom-block"},p7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},m7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"7.63ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 3372.6 1000","aria-hidden":"true"},f7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},T7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.186ex"},xmlns:"http://www.w3.org/2000/svg",width:"17.764ex",height:"1.781ex",role:"img",focusable:"false",viewBox:"0 -705 7851.8 787","aria-hidden":"true"},Q7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},g7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.186ex"},xmlns:"http://www.w3.org/2000/svg",width:"17.597ex",height:"1.781ex",role:"img",focusable:"false",viewBox:"0 -705 7777.8 787","aria-hidden":"true"},x7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},_7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.781ex"},xmlns:"http://www.w3.org/2000/svg",width:"37.278ex",height:"2.762ex",role:"img",focusable:"false",viewBox:"0 -876 16476.8 1221","aria-hidden":"true"},v7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},w7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.439ex"},xmlns:"http://www.w3.org/2000/svg",width:"10.657ex",height:"2.034ex",role:"img",focusable:"false",viewBox:"0 -705 4710.4 899","aria-hidden":"true"},y7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},M7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.439ex"},xmlns:"http://www.w3.org/2000/svg",width:"7.262ex",height:"2.034ex",role:"img",focusable:"false",viewBox:"0 -705 3209.8 899","aria-hidden":"true"},E7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},b7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.439ex"},xmlns:"http://www.w3.org/2000/svg",width:"10.964ex",height:"2.034ex",role:"img",focusable:"false",viewBox:"0 -705 4846.1 899","aria-hidden":"true"},k7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},S7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.495ex"},xmlns:"http://www.w3.org/2000/svg",width:"7.855ex",height:"2.09ex",role:"img",focusable:"false",viewBox:"0 -705 3471.8 923.8","aria-hidden":"true"},A7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},C7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.339ex"},xmlns:"http://www.w3.org/2000/svg",width:"12.545ex",height:"1.871ex",role:"img",focusable:"false",viewBox:"0 -677 5544.9 827","aria-hidden":"true"},L7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},R7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.339ex"},xmlns:"http://www.w3.org/2000/svg",width:"12.895ex",height:"1.869ex",role:"img",focusable:"false",viewBox:"0 -676 5699.8 826","aria-hidden":"true"},D7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},H7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.375ex"},xmlns:"http://www.w3.org/2000/svg",width:"12.771ex",height:"1.881ex",role:"img",focusable:"false",viewBox:"0 -666 5644.6 831.6","aria-hidden":"true"},F7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},P7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.495ex"},xmlns:"http://www.w3.org/2000/svg",width:"13.488ex",height:"2.024ex",role:"img",focusable:"false",viewBox:"0 -676 5961.8 894.8","aria-hidden":"true"},I7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},N7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.663ex"},xmlns:"http://www.w3.org/2000/svg",width:"46.529ex",height:"2.36ex",role:"img",focusable:"false",viewBox:"0 -750 20565.9 1043.1","aria-hidden":"true"},V7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},U7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.663ex"},xmlns:"http://www.w3.org/2000/svg",width:"52.033ex",height:"2.36ex",role:"img",focusable:"false",viewBox:"0 -750 22998.5 1043.1","aria-hidden":"true"},B7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},O7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.339ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.964ex",height:"1.342ex",role:"img",focusable:"false",viewBox:"0 -443 1310.2 593","aria-hidden":"true"},z7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},G7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.495ex"},xmlns:"http://www.w3.org/2000/svg",width:"3.557ex",height:"1.497ex",role:"img",focusable:"false",viewBox:"0 -443 1572.3 661.8","aria-hidden":"true"},Z7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},W7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.489ex"},xmlns:"http://www.w3.org/2000/svg",width:"8.87ex",height:"1.971ex",role:"img",focusable:"false",viewBox:"0 -655 3920.6 871","aria-hidden":"true"},X7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},q7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.489ex"},xmlns:"http://www.w3.org/2000/svg",width:"9.974ex",height:"2.375ex",role:"img",focusable:"false",viewBox:"0 -833.9 4408.4 1049.9","aria-hidden":"true"},j7={class:"tip custom-block"},Y7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},J7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"5.883ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 2600.2 1000","aria-hidden":"true"},K7={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},$7={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"0"},xmlns:"http://www.w3.org/2000/svg",width:"1.131ex",height:"1.507ex",role:"img",focusable:"false",viewBox:"0 -666 500 666","aria-hidden":"true"},tc={tabindex:"0",class:"MathJax",jax:"SVG",display:"true",style:{direction:"ltr",display:"block","text-align":"center",margin:"1em 0",position:"relative"}},ec={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-2.75ex"},xmlns:"http://www.w3.org/2000/svg",width:"19.082ex",height:"4.899ex",role:"img",focusable:"false",viewBox:"0 -950 8434.2 2165.5","aria-hidden":"true"},nc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},ic={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.186ex"},xmlns:"http://www.w3.org/2000/svg",width:"5.209ex",height:"1.781ex",role:"img",focusable:"false",viewBox:"0 -705 2302.6 787","aria-hidden":"true"},sc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},ac={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"0"},xmlns:"http://www.w3.org/2000/svg",width:"1.14ex",height:"1.545ex",role:"img",focusable:"false",viewBox:"0 -683 504 683","aria-hidden":"true"},rc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},oc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.489ex"},xmlns:"http://www.w3.org/2000/svg",width:"5.377ex",height:"1.995ex",role:"img",focusable:"false",viewBox:"0 -666 2376.6 882","aria-hidden":"true"},lc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},dc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.023ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.061ex",height:"1.618ex",role:"img",focusable:"false",viewBox:"0 -705 469 715","aria-hidden":"true"},hc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},cc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.489ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.229ex",height:"1.486ex",role:"img",focusable:"false",viewBox:"0 -441 543 657","aria-hidden":"true"},uc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},pc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"8.374ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 3701.2 1000","aria-hidden":"true"},mc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},fc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.489ex"},xmlns:"http://www.w3.org/2000/svg",width:"7.307ex",height:"2.662ex",role:"img",focusable:"false",viewBox:"0 -960.5 3229.6 1176.5","aria-hidden":"true"},Tc={class:"info custom-block"},Qc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},gc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.489ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.332ex",height:"2.375ex",role:"img",focusable:"false",viewBox:"0 -833.9 1030.8 1049.9","aria-hidden":"true"},xc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},_c={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.489ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.229ex",height:"1.486ex",role:"img",focusable:"false",viewBox:"0 -441 543 657","aria-hidden":"true"},vc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},wc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.439ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.138ex",height:"1.439ex",role:"img",focusable:"false",viewBox:"0 -442 503 636","aria-hidden":"true"},yc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Mc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"0"},xmlns:"http://www.w3.org/2000/svg",width:"1.636ex",height:"1.545ex",role:"img",focusable:"false",viewBox:"0 -683 723 683","aria-hidden":"true"},Ec={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},bc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.048ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.717ex",height:"1.593ex",role:"img",focusable:"false",viewBox:"0 -683 759 704","aria-hidden":"true"},kc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Sc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.64ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1167 1000","aria-hidden":"true"},Ac={tabindex:"0",class:"MathJax",jax:"SVG",display:"true",style:{direction:"ltr",display:"block","text-align":"center",margin:"1em 0",position:"relative"}},Cc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.781ex"},xmlns:"http://www.w3.org/2000/svg",width:"45.219ex",height:"3.331ex",role:"img",focusable:"false",viewBox:"0 -1127.4 19986.6 1472.4","aria-hidden":"true"},Lc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Rc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.439ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.353ex",height:"1.439ex",role:"img",focusable:"false",viewBox:"0 -442 1040.2 636","aria-hidden":"true"},Dc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Hc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.439ex"},xmlns:"http://www.w3.org/2000/svg",width:"9.435ex",height:"1.946ex",role:"img",focusable:"false",viewBox:"0 -666 4170.1 860","aria-hidden":"true"},Fc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Pc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.489ex"},xmlns:"http://www.w3.org/2000/svg",width:"15.114ex",height:"2.442ex",role:"img",focusable:"false",viewBox:"0 -863.5 6680.4 1079.5","aria-hidden":"true"},Ic={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Nc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.781ex"},xmlns:"http://www.w3.org/2000/svg",width:"9.943ex",height:"2.567ex",role:"img",focusable:"false",viewBox:"0 -789.7 4394.7 1134.7","aria-hidden":"true"},Vc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Uc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.439ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.138ex",height:"1.439ex",role:"img",focusable:"false",viewBox:"0 -442 503 636","aria-hidden":"true"},Bc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Oc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.489ex"},xmlns:"http://www.w3.org/2000/svg",width:"8.268ex",height:"1.995ex",role:"img",focusable:"false",viewBox:"0 -666 3654.6 882","aria-hidden":"true"},zc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Gc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.781ex"},xmlns:"http://www.w3.org/2000/svg",width:"5.95ex",height:"2.736ex",role:"img",focusable:"false",viewBox:"0 -864.2 2630.1 1209.2","aria-hidden":"true"},Zc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Wc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"0"},xmlns:"http://www.w3.org/2000/svg",width:"1.131ex",height:"1.507ex",role:"img",focusable:"false",viewBox:"0 -666 500 666","aria-hidden":"true"},Xc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},qc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.439ex"},xmlns:"http://www.w3.org/2000/svg",width:"5.789ex",height:"1.946ex",role:"img",focusable:"false",viewBox:"0 -666 2558.6 860","aria-hidden":"true"},jc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Yc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.048ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.717ex",height:"1.593ex",role:"img",focusable:"false",viewBox:"0 -683 759 704","aria-hidden":"true"},Jc={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},Kc={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.64ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1167 1000","aria-hidden":"true"},$c={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},t8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.439ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.353ex",height:"1.439ex",role:"img",focusable:"false",viewBox:"0 -442 1040.2 636","aria-hidden":"true"},e8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},n8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.982ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1318 1000","aria-hidden":"true"},i8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},s8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.64ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1167 1000","aria-hidden":"true"},a8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},r8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.489ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.229ex",height:"1.486ex",role:"img",focusable:"false",viewBox:"0 -441 543 657","aria-hidden":"true"},o8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},l8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"5.238ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 2315 1000","aria-hidden":"true"},d8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},h8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.489ex"},xmlns:"http://www.w3.org/2000/svg",width:"2.989ex",height:"1.995ex",role:"img",focusable:"false",viewBox:"0 -666 1321 882","aria-hidden":"true"},c8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},u8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"5.883ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 2600.2 1000","aria-hidden":"true"},p8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},m8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"11.99ex",height:"2.515ex",role:"img",focusable:"false",viewBox:"0 -861.5 5299.6 1111.5","aria-hidden":"true"},f8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},T8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.489ex"},xmlns:"http://www.w3.org/2000/svg",width:"1.229ex",height:"1.486ex",role:"img",focusable:"false",viewBox:"0 -441 543 657","aria-hidden":"true"},Q8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},g8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"0"},xmlns:"http://www.w3.org/2000/svg",width:"5.028ex",height:"1.532ex",role:"img",focusable:"false",viewBox:"0 -677 2222.4 677","aria-hidden":"true"},x8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},_8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.663ex"},xmlns:"http://www.w3.org/2000/svg",width:"18.345ex",height:"2.36ex",role:"img",focusable:"false",viewBox:"0 -750 8108.7 1043.1","aria-hidden":"true"},v8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},w8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.495ex"},xmlns:"http://www.w3.org/2000/svg",width:"9.539ex",height:"1.814ex",role:"img",focusable:"false",viewBox:"0 -583 4216.1 801.8","aria-hidden":"true"},y8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},M8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"3.688ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1630 1000","aria-hidden":"true"},E8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},b8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"3.688ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 1630 1000","aria-hidden":"true"},k8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},S8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.489ex"},xmlns:"http://www.w3.org/2000/svg",width:"14.051ex",height:"1.995ex",role:"img",focusable:"false",viewBox:"0 -666 6210.6 882","aria-hidden":"true"},A8={class:"tip custom-block"},C8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},L8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.566ex"},xmlns:"http://www.w3.org/2000/svg",width:"14.038ex",height:"2.262ex",role:"img",focusable:"false",viewBox:"0 -750 6204.8 1000","aria-hidden":"true"},R8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},D8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.025ex"},xmlns:"http://www.w3.org/2000/svg",width:"3.45ex",height:"1.62ex",role:"img",focusable:"false",viewBox:"0 -705 1524.8 716","aria-hidden":"true"},H8={class:"MathJax",jax:"SVG",style:{direction:"ltr",position:"relative"}},F8={style:{overflow:"visible","min-height":"1px","min-width":"1px","vertical-align":"-0.025ex"},xmlns:"http://www.w3.org/2000/svg",width:"4.437ex",height:"1.912ex",role:"img",focusable:"false",viewBox:"0 -833.9 1961.3 844.9","aria-hidden":"true"},B8=JSON.parse('{"title":"Simulate coherent noise","description":"","frontmatter":{"title":"Simulate coherent noise","outline":2},"headers":[],"relativePath":"tutorials/coherent.md","filePath":"tutorials/coherent.md"}'),P8={name:"tutorials/coherent.md"},O8=Object.assign(P8,{setup(s){return(t,e)=>{const i=ma("Badge"),a=ma("SvelteIsland"),r=ma("LivePython");return et(),nt("div",null,[n("h1",fd,[e[0]||(e[0]=v("Simulate coherent noise ",-1)),un(i,{type:"info",text:"Tutorial 05 of 10"}),e[1]||(e[1]=v()),e[2]||(e[2]=n("a",{class:"header-anchor",href:"#simulate-coherent-noise","aria-label":'Permalink to "Simulate coherent noise <Badge type="info" text="Tutorial 05 of 10" />"'},"​",-1))]),e[481]||(e[481]=n("h2",{id:"look-past-the-coin-flip",tabindex:"-1"},[v("Look past the coin flip "),n("a",{class:"header-anchor",href:"#look-past-the-coin-flip","aria-label":'Permalink to "Look past the coin flip"'},"​")],-1)),n("p",null,[e[9]||(e[9]=v("The textbook picture of quantum noise is a coin flip. With some probability a qubit suffers a random Pauli ",-1)),n("mjx-container",Td,[(et(),nt("svg",Qd,[...e[3]||(e[3]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D44B",d:"M42 0H40Q26 0 26 11Q26 15 29 27Q33 41 36 43T55 46Q141 49 190 98Q200 108 306 224T411 342Q302 620 297 625Q288 636 234 637H206Q200 643 200 645T202 664Q206 677 212 683H226Q260 681 347 681Q380 681 408 681T453 682T473 682Q490 682 490 671Q490 670 488 658Q484 643 481 640T465 637Q434 634 411 620L488 426L541 485Q646 598 646 610Q646 628 622 635Q617 635 609 637Q594 637 594 648Q594 650 596 664Q600 677 606 683H618Q619 683 643 683T697 681T738 680Q828 680 837 683H845Q852 676 852 672Q850 647 840 637H824Q790 636 763 628T722 611T698 593L687 584Q687 585 592 480L505 384Q505 383 536 304T601 142T638 56Q648 47 699 46Q734 46 734 37Q734 35 732 23Q728 7 725 4T711 1Q708 1 678 1T589 2Q528 2 496 2T461 1Q444 1 444 10Q444 11 446 25Q448 35 450 39T455 44T464 46T480 47T506 54Q523 62 523 64Q522 64 476 181L429 299Q241 95 236 84Q232 76 232 72Q232 53 261 47Q262 47 267 47T273 46Q276 46 277 46T280 45T283 42T284 35Q284 26 282 19Q279 6 276 4T261 1Q258 1 243 1T201 2T142 2Q64 2 42 0Z",style:{"stroke-width":"3"}})])])],-1)])])),e[4]||(e[4]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"X")])],-1))]),e[10]||(e[10]=v(", ",-1)),n("mjx-container",gd,[(et(),nt("svg",xd,[...e[5]||(e[5]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D44C",d:"M66 637Q54 637 49 637T39 638T32 641T30 647T33 664T42 682Q44 683 56 683Q104 680 165 680Q288 680 306 683H316Q322 677 322 674T320 656Q316 643 310 637H298Q242 637 242 624Q242 619 292 477T343 333L346 336Q350 340 358 349T379 373T411 410T454 461Q546 568 561 587T577 618Q577 634 545 637Q528 637 528 647Q528 649 530 661Q533 676 535 679T549 683Q551 683 578 682T657 680Q684 680 713 681T746 682Q763 682 763 673Q763 669 760 657T755 643Q753 637 734 637Q662 632 617 587Q608 578 477 424L348 273L322 169Q295 62 295 57Q295 46 363 46Q379 46 384 45T390 35Q390 33 388 23Q384 6 382 4T366 1Q361 1 324 1T232 2Q170 2 138 2T102 1Q84 1 84 9Q84 14 87 24Q88 27 89 30T90 35T91 39T93 42T96 44T101 45T107 45T116 46T129 46Q168 47 180 50T198 63Q201 68 227 171L252 274L129 623Q128 624 127 625T125 627T122 629T118 631T113 633T105 634T96 635T83 636T66 637Z",style:{"stroke-width":"3"}})])])],-1)])])),e[6]||(e[6]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"Y")])],-1))]),e[11]||(e[11]=v(", or ",-1)),n("mjx-container",_d,[(et(),nt("svg",vd,[...e[7]||(e[7]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D44D",d:"M58 8Q58 23 64 35Q64 36 329 334T596 635L586 637Q575 637 512 637H500H476Q442 637 420 635T365 624T311 598T266 548T228 469Q227 466 226 463T224 458T223 453T222 450L221 448Q218 443 202 443Q185 443 182 453L214 561Q228 606 241 651Q249 679 253 681Q256 683 487 683H718Q723 678 723 675Q723 673 717 649Q189 54 188 52L185 49H274Q369 50 377 51Q452 60 500 100T579 247Q587 272 590 277T603 282H607Q628 282 628 271Q547 5 541 2Q538 0 300 0H124Q58 0 58 8Z",style:{"stroke-width":"3"}})])])],-1)])])),e[8]||(e[8]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"Z")])],-1))]),e[12]||(e[12]=v(". A matching or belief-propagation decoder lives in that world of independent, ",-1)),e[13]||(e[13]=n("em",null,"stochastic",-1)),e[14]||(e[14]=v(" Pauli errors.",-1))]),e[482]||(e[482]=n("p",null,"Real hardware has two failure modes that do not fit this picture:",-1)),n("ul",null,[n("li",null,[e[17]||(e[17]=n("strong",null,"A miscalibrated gate",-1)),e[18]||(e[18]=v(" over- or under-rotates by a fixed angle every time. This is a ",-1)),e[19]||(e[19]=n("strong",null,"coherent",-1)),e[20]||(e[20]=v(" error ",-1)),n("mjx-container",wd,[(et(),nt("svg",yd,[...e[15]||(e[15]=[dt("",1)])])),e[16]||(e[16]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msup",null,[n("mi",null,"e"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",null,"−"),n("mi",null,"i"),n("mi",null,"θ"),n("mi",null,"P"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",null,"/")]),n("mn",null,"2")])])])],-1))]),e[21]||(e[21]=v(". Nothing is random: the same small tilt happens every shot, and the tilts ",-1)),e[22]||(e[22]=n("em",null,"add up",-1)),e[23]||(e[23]=v(".",-1))]),n("li",null,[e[30]||(e[30]=n("strong",null,"Energy leaks",-1)),e[31]||(e[31]=v(" to the environment. An excited ",-1)),n("mjx-container",Md,[(et(),nt("svg",Ed,[...e[24]||(e[24]=[dt("",1)])])),e[25]||(e[25]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mn",null,"1")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[32]||(e[32]=v(" decays toward ",-1)),n("mjx-container",bd,[(et(),nt("svg",kd,[...e[26]||(e[26]=[dt("",1)])])),e[27]||(e[27]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mn",null,"0")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[33]||(e[33]=v(" with probability ",-1)),n("mjx-container",Sd,[(et(),nt("svg",Ad,[...e[28]||(e[28]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D45D",d:"M23 287Q24 290 25 295T30 317T40 348T55 381T75 411T101 433T134 442Q209 442 230 378L240 387Q302 442 358 442Q423 442 460 395T497 281Q497 173 421 82T249 -10Q227 -10 210 -4Q199 1 187 11T168 28L161 36Q160 35 139 -51T118 -138Q118 -144 126 -145T163 -148H188Q194 -155 194 -157T191 -175Q188 -187 185 -190T172 -194Q170 -194 161 -194T127 -193T65 -192Q-5 -192 -24 -194H-32Q-39 -187 -39 -183Q-37 -156 -26 -148H-6Q28 -147 33 -136Q36 -130 94 103T155 350Q156 355 156 364Q156 405 131 405Q109 405 94 377T71 316T59 280Q57 278 43 278H29Q23 284 23 287ZM178 102Q200 26 252 26Q282 26 310 49T356 107Q374 141 392 215T411 325V331Q411 405 350 405Q339 405 328 402T306 393T286 380T269 365T254 350T243 336T235 326L232 322Q232 321 229 308T218 264T204 212Q178 106 178 102Z",style:{"stroke-width":"3"}})])])],-1)])])),e[29]||(e[29]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"p")])],-1))]),e[34]||(e[34]=v(". This is ",-1)),e[35]||(e[35]=n("strong",null,"amplitude damping",-1)),e[36]||(e[36]=v(", and it has a preferred direction.",-1))])]),e[483]||(e[483]=n("p",null,"Neither is a random Pauli flip. A Clifford simulator such as qliff applies only Clifford gates to stabilizer states, so at first glance it cannot run these channels at all.",-1)),e[484]||(e[484]=n("p",null,[v("The fix, and the engine of this page, is to write each channel as a "),n("strong",null,"signed"),v(" mix of Cliffords. Build the intuition on the Bloch sphere first.")],-1)),e[485]||(e[485]=n("h2",{id:"rotate-a-qubit-state",tabindex:"-1"},[v("Rotate a qubit state "),n("a",{class:"header-anchor",href:"#rotate-a-qubit-state","aria-label":'Permalink to "Rotate a qubit state"'},"​")],-1)),n("p",null,[e[45]||(e[45]=v("A single qubit's pure state is a point on the unit sphere. ",-1)),n("mjx-container",Cd,[(et(),nt("svg",Ld,[...e[37]||(e[37]=[dt("",1)])])),e[38]||(e[38]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mn",null,"0")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[46]||(e[46]=v(" sits at the north pole and ",-1)),n("mjx-container",Rd,[(et(),nt("svg",Dd,[...e[39]||(e[39]=[dt("",1)])])),e[40]||(e[40]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mn",null,"1")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[47]||(e[47]=v(" at the south, with ",-1)),n("mjx-container",Hd,[(et(),nt("svg",Fd,[...e[41]||(e[41]=[dt("",1)])])),e[42]||(e[42]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",null,"+")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[48]||(e[48]=v(" and ",-1)),n("mjx-container",Pd,[(et(),nt("svg",Id,[...e[43]||(e[43]=[dt("",1)])])),e[44]||(e[44]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",null,"+"),n("mi",null,"i")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[49]||(e[49]=v(" on the equator.",-1))]),n("p",null,[e[52]||(e[52]=v("Clifford gates are ",-1)),e[53]||(e[53]=n("em",null,"discrete",-1)),e[54]||(e[54]=v(" quarter and half turns of the sphere. A coherent rotation ",-1)),n("mjx-container",Nd,[(et(),nt("svg",Vd,[...e[50]||(e[50]=[dt("",1)])])),e[51]||(e[51]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"R"),n("mi",null,"Z")]),n("mo",{stretchy:"false"},"("),n("mi",null,"θ"),n("mo",{stretchy:"false"},")")])],-1))]),e[55]||(e[55]=v(" is a ",-1)),e[56]||(e[56]=n("em",null,"continuous",-1)),e[57]||(e[57]=v(" turn about the z-axis. Drag to orbit.",-1))]),e[486]||(e[486]=n("p",null,[n("strong",null,"Bloch playground")],-1)),un(a,{component:Ui(id)},null,8,["component"]),e[487]||(e[487]=n("p",null,"Legend:",-1)),n("ul",null,[n("li",null,[e[66]||(e[66]=v("x = ",-1)),n("mjx-container",Ud,[(et(),nt("svg",Bd,[...e[58]||(e[58]=[dt("",1)])])),e[59]||(e[59]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",null,"+")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[67]||(e[67]=v(", y = ",-1)),n("mjx-container",Od,[(et(),nt("svg",zd,[...e[60]||(e[60]=[dt("",1)])])),e[61]||(e[61]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",null,"+"),n("mi",null,"i")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[68]||(e[68]=v(", z = ",-1)),n("mjx-container",Gd,[(et(),nt("svg",Zd,[...e[62]||(e[62]=[dt("",1)])])),e[63]||(e[63]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mn",null,"0")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[69]||(e[69]=v(" and ",-1)),n("mjx-container",Wd,[(et(),nt("svg",Xd,[...e[64]||(e[64]=[dt("",1)])])),e[65]||(e[65]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mn",null,"1")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))])]),n("li",null,[e[72]||(e[72]=v("arrow = ",-1)),n("mjx-container",qd,[(et(),nt("svg",jd,[...e[70]||(e[70]=[dt("",1)])])),e[71]||(e[71]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mi",null,"ψ")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[73]||(e[73]=v(", ghost = the state before the rotation",-1))]),n("li",null,[e[76]||(e[76]=v("arc = the ",-1)),n("mjx-container",Yd,[(et(),nt("svg",Jd,[...e[74]||(e[74]=[dt("",1)])])),e[75]||(e[75]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"R"),n("mi",null,"Z")]),n("mo",{stretchy:"false"},"("),n("mi",null,"θ"),n("mo",{stretchy:"false"},")")])],-1))]),e[77]||(e[77]=v(" sweep",-1))])]),n("div",Kd,[e[89]||(e[89]=n("p",{class:"custom-block-title"},"Why the amplitude matters",-1)),n("p",null,[e[82]||(e[82]=v("After ",-1)),n("mjx-container",$d,[(et(),nt("svg",th,[...e[78]||(e[78]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D445",d:"M230 637Q203 637 198 638T193 649Q193 676 204 682Q206 683 378 683Q550 682 564 680Q620 672 658 652T712 606T733 563T739 529Q739 484 710 445T643 385T576 351T538 338L545 333Q612 295 612 223Q612 212 607 162T602 80V71Q602 53 603 43T614 25T640 16Q668 16 686 38T712 85Q717 99 720 102T735 105Q755 105 755 93Q755 75 731 36Q693 -21 641 -21H632Q571 -21 531 4T487 82Q487 109 502 166T517 239Q517 290 474 313Q459 320 449 321T378 323H309L277 193Q244 61 244 59Q244 55 245 54T252 50T269 48T302 46H333Q339 38 339 37T336 19Q332 6 326 0H311Q275 2 180 2Q146 2 117 2T71 2T50 1Q33 1 33 10Q33 12 36 24Q41 43 46 45Q50 46 61 46H67Q94 46 127 49Q141 52 146 61Q149 65 218 339T287 628Q287 635 230 637ZM630 554Q630 586 609 608T523 636Q521 636 500 636T462 637H440Q393 637 386 627Q385 624 352 494T319 361Q319 360 388 360Q466 361 492 367Q556 377 592 426Q608 449 619 486T630 554Z",style:{"stroke-width":"3"}})])])],-1)])])),e[79]||(e[79]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"R")])],-1))]),e[83]||(e[83]=v(" identical small rotations the net tilt is ",-1)),n("mjx-container",eh,[(et(),nt("svg",nh,[...e[80]||(e[80]=[dt("",1)])])),e[81]||(e[81]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"R"),n("mi",null,"θ")])],-1))]),e[84]||(e[84]=v(": it grows ",-1)),e[85]||(e[85]=n("em",null,"linearly",-1)),e[86]||(e[86]=v(". Model the same gate as a random Pauli flip, and the errors add in ",-1)),e[87]||(e[87]=n("em",null,"probability",-1)),e[88]||(e[88]=v(" and grow far slower. That mismatch is the central problem, and the next section puts numbers on it.",-1))])]),e[488]||(e[488]=n("h2",{id:"compare-amplitude-and-probability",tabindex:"-1"},[v("Compare amplitude and probability "),n("a",{class:"header-anchor",href:"#compare-amplitude-and-probability","aria-label":'Permalink to "Compare amplitude and probability"'},"​")],-1)),n("p",null,[e[92]||(e[92]=v("Take an over-rotation by angle ",-1)),n("mjx-container",ih,[(et(),nt("svg",sh,[...e[90]||(e[90]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D703",d:"M35 200Q35 302 74 415T180 610T319 704Q320 704 327 704T339 705Q393 701 423 656Q462 596 462 495Q462 380 417 261T302 66T168 -10H161Q125 -10 99 10T60 63T41 130T35 200ZM383 566Q383 668 330 668Q294 668 260 623T204 521T170 421T157 371Q206 370 254 370L351 371Q352 372 359 404T375 484T383 566ZM113 132Q113 26 166 26Q181 26 198 36T239 74T287 161T335 307L340 324H145Q145 321 136 286T120 208T113 132Z",style:{"stroke-width":"3"}})])])],-1)])])),e[91]||(e[91]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"θ")])],-1))]),e[93]||(e[93]=v(' and ask how big the error is. There are two natural ways to measure "size", and they disagree:',-1))]),n("ul",null,[n("li",null,[e[98]||(e[98]=v("A ",-1)),e[99]||(e[99]=n("strong",null,"coherent",-1)),e[100]||(e[100]=v(" rotation tilts the state by an ",-1)),e[101]||(e[101]=n("em",null,"amplitude",-1)),e[102]||(e[102]=v(" that grows like ",-1)),n("mjx-container",ah,[(et(),nt("svg",rh,[...e[94]||(e[94]=[dt("",1)])])),e[95]||(e[95]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"sin"),n("mo",{"data-mjx-texclass":"NONE"},"⁡"),n("mi",null,"θ"),n("mo",null,"≈"),n("mi",null,"θ")])],-1))]),e[103]||(e[103]=v(" for small ",-1)),n("mjx-container",oh,[(et(),nt("svg",lh,[...e[96]||(e[96]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D703",d:"M35 200Q35 302 74 415T180 610T319 704Q320 704 327 704T339 705Q393 701 423 656Q462 596 462 495Q462 380 417 261T302 66T168 -10H161Q125 -10 99 10T60 63T41 130T35 200ZM383 566Q383 668 330 668Q294 668 260 623T204 521T170 421T157 371Q206 370 254 370L351 371Q352 372 359 404T375 484T383 566ZM113 132Q113 26 166 26Q181 26 198 36T239 74T287 161T335 307L340 324H145Q145 321 136 286T120 208T113 132Z",style:{"stroke-width":"3"}})])])],-1)])])),e[97]||(e[97]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"θ")])],-1))]),e[104]||(e[104]=v(".",-1))]),n("li",null,[e[107]||(e[107]=v('The "equivalent" ',-1)),e[108]||(e[108]=n("strong",null,"Pauli (depolarizing) approximation",-1)),e[109]||(e[109]=v(" flips with a ",-1)),e[110]||(e[110]=n("em",null,"probability",-1)),e[111]||(e[111]=v(" like ",-1)),n("mjx-container",dh,[(et(),nt("svg",hh,[...e[105]||(e[105]=[dt("",1)])])),e[106]||(e[106]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msup",null,[n("mi",null,"sin"),n("mn",null,"2")]),n("mo",{"data-mjx-texclass":"NONE"},"⁡"),n("mo",{stretchy:"false"},"("),n("mi",null,"θ"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",null,"/")]),n("mn",null,"2"),n("mo",{stretchy:"false"},")"),n("mo",null,"≈"),n("msup",null,[n("mi",null,"θ"),n("mn",null,"2")]),n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",null,"/")]),n("mn",null,"4")])],-1))]),e[112]||(e[112]=v(", quadratically smaller for small angles.",-1))])]),e[489]||(e[489]=n("p",null,[n("strong",null,"Amplitude against probability")],-1)),un(a,{component:Ui(ad)},null,8,["component"]),e[490]||(e[490]=n("p",null,"Legend:",-1)),n("ul",null,[n("li",null,[e[115]||(e[115]=v("solid = coherent amplitude ",-1)),n("mjx-container",ch,[(et(),nt("svg",uh,[...e[113]||(e[113]=[dt("",1)])])),e[114]||(e[114]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mo",null,"∝"),n("mi",null,"θ")])],-1))])]),n("li",null,[e[118]||(e[118]=v("dashed = Pauli probability ",-1)),n("mjx-container",ph,[(et(),nt("svg",mh,[...e[116]||(e[116]=[dt("",1)])])),e[117]||(e[117]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mo",null,"∝"),n("msup",null,[n("mi",null,"θ"),n("mn",null,"2")])])],-1))])]),n("li",null,[e[121]||(e[121]=v("marker = ",-1)),n("mjx-container",fh,[(et(),nt("svg",Th,[...e[119]||(e[119]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D703",d:"M35 200Q35 302 74 415T180 610T319 704Q320 704 327 704T339 705Q393 701 423 656Q462 596 462 495Q462 380 417 261T302 66T168 -10H161Q125 -10 99 10T60 63T41 130T35 200ZM383 566Q383 668 330 668Q294 668 260 623T204 521T170 421T157 371Q206 370 254 370L351 371Q352 372 359 404T375 484T383 566ZM113 132Q113 26 166 26Q181 26 198 36T239 74T287 161T335 307L340 324H145Q145 321 136 286T120 208T113 132Z",style:{"stroke-width":"3"}})])])],-1)])])),e[120]||(e[120]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"θ")])],-1))])])]),n("div",Qh,[e[131]||(e[131]=n("p",{class:"custom-block-title"},"A Pauli approximation is systematically optimistic",-1)),n("p",null,[e[126]||(e[126]=v("Coherent errors grow in amplitude (",-1)),n("mjx-container",gh,[(et(),nt("svg",xh,[...e[122]||(e[122]=[dt("",1)])])),e[123]||(e[123]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mo",null,"∝"),n("mi",null,"θ")])],-1))]),e[127]||(e[127]=v("), and a Pauli error of the same strength grows in probability (",-1)),n("mjx-container",_h,[(et(),nt("svg",vh,[...e[124]||(e[124]=[dt("",1)])])),e[125]||(e[125]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mo",null,"∝"),n("msup",null,[n("mi",null,"θ"),n("mn",null,"2")])])],-1))]),e[128]||(e[128]=v('). So "the nearest Pauli channel" ',-1)),e[129]||(e[129]=n("em",null,"under-counts",-1)),e[130]||(e[130]=v(" the damage.",-1))]),e[132]||(e[132]=n("p",null,"The gap is worst where it matters: small angles per gate that add up over thousands of rounds. A faithful simulator keeps the coherence, and the signed mix below does that.",-1))]),e[491]||(e[491]=n("h2",{id:"split-rz-θ-into-cliffords",tabindex:"-1"},[v("Split RZ(θ) into Cliffords "),n("a",{class:"header-anchor",href:"#split-rz-θ-into-cliffords","aria-label":'Permalink to "Split RZ(θ) into Cliffords"'},"​")],-1)),n("p",null,[e[145]||(e[145]=v("qliff writes the non-Clifford rotation ",-1)),n("mjx-container",wh,[(et(),nt("svg",yh,[...e[133]||(e[133]=[dt("",1)])])),e[134]||(e[134]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"R"),n("mi",null,"Z")]),n("mo",{stretchy:"false"},"("),n("mi",null,"θ"),n("mo",{stretchy:"false"},")"),n("mo",null,"="),n("msup",null,[n("mi",null,"e"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",null,"−"),n("mi",null,"i"),n("mi",null,"θ"),n("mi",null,"Z"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",null,"/")]),n("mn",null,"2")])])])],-1))]),e[146]||(e[146]=v(" as a ",-1)),e[147]||(e[147]=n("strong",null,"signed quasiprobability mix",-1)),e[148]||(e[148]=v(" over the four Cliffords ",-1)),e[149]||(e[149]=n("em",null,"diagonal in Z",-1)),e[150]||(e[150]=v(". These are the identity ",-1)),n("mjx-container",Mh,[(et(),nt("svg",Eh,[...e[135]||(e[135]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D43C",d:"M43 1Q26 1 26 10Q26 12 29 24Q34 43 39 45Q42 46 54 46H60Q120 46 136 53Q137 53 138 54Q143 56 149 77T198 273Q210 318 216 344Q286 624 286 626Q284 630 284 631Q274 637 213 637H193Q184 643 189 662Q193 677 195 680T209 683H213Q285 681 359 681Q481 681 487 683H497Q504 676 504 672T501 655T494 639Q491 637 471 637Q440 637 407 634Q393 631 388 623Q381 609 337 432Q326 385 315 341Q245 65 245 59Q245 52 255 50T307 46H339Q345 38 345 37T342 19Q338 6 332 0H316Q279 2 179 2Q143 2 113 2T65 2T43 1Z",style:{"stroke-width":"3"}})])])],-1)])])),e[136]||(e[136]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"I")])],-1))]),e[151]||(e[151]=v(", the phase flip ",-1)),n("mjx-container",bh,[(et(),nt("svg",kh,[...e[137]||(e[137]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D44D",d:"M58 8Q58 23 64 35Q64 36 329 334T596 635L586 637Q575 637 512 637H500H476Q442 637 420 635T365 624T311 598T266 548T228 469Q227 466 226 463T224 458T223 453T222 450L221 448Q218 443 202 443Q185 443 182 453L214 561Q228 606 241 651Q249 679 253 681Q256 683 487 683H718Q723 678 723 675Q723 673 717 649Q189 54 188 52L185 49H274Q369 50 377 51Q452 60 500 100T579 247Q587 272 590 277T603 282H607Q628 282 628 271Q547 5 541 2Q538 0 300 0H124Q58 0 58 8Z",style:{"stroke-width":"3"}})])])],-1)])])),e[138]||(e[138]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"Z")])],-1))]),e[152]||(e[152]=v(", and the ",-1)),n("mjx-container",Sh,[(et(),nt("svg",Ah,[...e[139]||(e[139]=[dt("",1)])])),e[140]||(e[140]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mo",null,"±"),n("msup",null,[n("mn",null,"90"),n("mo",null,"∘")])])],-1))]),e[153]||(e[153]=v(" phase gates ",-1)),n("mjx-container",Ch,[(et(),nt("svg",Lh,[...e[141]||(e[141]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D446",d:"M308 24Q367 24 416 76T466 197Q466 260 414 284Q308 311 278 321T236 341Q176 383 176 462Q176 523 208 573T273 648Q302 673 343 688T407 704H418H425Q521 704 564 640Q565 640 577 653T603 682T623 704Q624 704 627 704T632 705Q645 705 645 698T617 577T585 459T569 456Q549 456 549 465Q549 471 550 475Q550 478 551 494T553 520Q553 554 544 579T526 616T501 641Q465 662 419 662Q362 662 313 616T263 510Q263 480 278 458T319 427Q323 425 389 408T456 390Q490 379 522 342T554 242Q554 216 546 186Q541 164 528 137T492 78T426 18T332 -20Q320 -22 298 -22Q199 -22 144 33L134 44L106 13Q83 -14 78 -18T65 -22Q52 -22 52 -14Q52 -11 110 221Q112 227 130 227H143Q149 221 149 216Q149 214 148 207T144 186T142 153Q144 114 160 87T203 47T255 29T308 24Z",style:{"stroke-width":"3"}})])])],-1)])])),e[142]||(e[142]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"S")])],-1))]),e[154]||(e[154]=v(" and ",-1)),n("mjx-container",Rh,[(et(),nt("svg",Dh,[...e[143]||(e[143]=[dt("",1)])])),e[144]||(e[144]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msup",null,[n("mi",null,"S"),n("mo",null,"†")])])],-1))]),e[155]||(e[155]=v(":",-1))]),n("mjx-container",Hh,[(et(),nt("svg",Fh,[...e[156]||(e[156]=[dt("",1)])])),e[157]||(e[157]=n("mjx-assistive-mml",{unselectable:"on",display:"block",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",overflow:"hidden",width:"100%"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML",display:"block"},[n("msub",null,[n("mi",null,"R"),n("mi",null,"Z")]),n("mo",{stretchy:"false"},"("),n("mi",null,"θ"),n("mo",{stretchy:"false"},")"),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.278em"})]),n("mo",null,"="),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.278em"})]),n("munder",null,[n("mo",{"data-mjx-texclass":"OP"},"∑"),n("mi",null,"k")]),n("msub",null,[n("mi",null,"w"),n("mi",null,"k")]),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.167em"})]),n("msub",null,[n("mi",null,"C"),n("mi",null,"k")]),n("mo",null,","),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"2em"})]),n("msub",null,[n("mi",null,"C"),n("mi",null,"k")]),n("mo",null,"∈"),n("mo",{fence:"false",stretchy:"false"},"{"),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.167em"})]),n("mi",null,"I"),n("mo",null,","),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.278em"})]),n("mi",null,"Z"),n("mo",null,","),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.278em"})]),n("mi",null,"S"),n("mo",null,","),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.278em"})]),n("msup",null,[n("mi",null,"S"),n("mo",null,"†")]),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.167em"})]),n("mo",{fence:"false",stretchy:"false"},"}"),n("mo",null,".")])],-1))]),n("p",null,[e[166]||(e[166]=v("The ",-1)),n("mjx-container",Ph,[(et(),nt("svg",Ih,[...e[158]||(e[158]=[dt("",1)])])),e[159]||(e[159]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"w"),n("mi",null,"k")])])],-1))]),e[167]||(e[167]=v(" are real but may be ",-1)),e[168]||(e[168]=n("em",null,"negative",-1)),e[169]||(e[169]=v(": this is a quasiprobability, not a probability. Write ",-1)),n("mjx-container",Nh,[(et(),nt("svg",Vh,[...e[160]||(e[160]=[dt("",1)])])),e[161]||(e[161]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"c"),n("mo",null,"="),n("mi",null,"cos"),n("mo",{"data-mjx-texclass":"NONE"},"⁡"),n("mi",null,"θ")])],-1))]),e[170]||(e[170]=v(", ",-1)),n("mjx-container",Uh,[(et(),nt("svg",Bh,[...e[162]||(e[162]=[dt("",1)])])),e[163]||(e[163]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"s"),n("mo",null,"="),n("mi",null,"sin"),n("mo",{"data-mjx-texclass":"NONE"},"⁡"),n("mi",null,"θ")])],-1))]),e[171]||(e[171]=v(" and the shared offset ",-1)),n("mjx-container",Oh,[(et(),nt("svg",zh,[...e[164]||(e[164]=[dt("",1)])])),e[165]||(e[165]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"β"),n("mo",null,"="),n("mstyle",{displaystyle:"false",scriptlevel:"0"},[n("mfrac",null,[n("mrow",null,[n("mn",null,"1"),n("mo",null,"−"),n("mi",null,"c"),n("mo",null,"−"),n("mi",null,"s")]),n("mn",null,"4")])])])],-1))]),e[172]||(e[172]=v(". The four branch weights are:",-1))]),n("mjx-container",Gh,[(et(),nt("svg",Zh,[...e[173]||(e[173]=[dt("",1)])])),e[174]||(e[174]=n("mjx-assistive-mml",{unselectable:"on",display:"block",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",overflow:"hidden",width:"100%"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML",display:"block"},[n("msub",null,[n("mi",null,"w"),n("mi",null,"I")]),n("mo",null,"="),n("mi",null,"β"),n("mo",null,"+"),n("mi",null,"c"),n("mo",null,","),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"1em"})]),n("msub",null,[n("mi",null,"w"),n("mi",null,"Z")]),n("mo",null,"="),n("mi",null,"β"),n("mo",null,","),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"1em"})]),n("msub",null,[n("mi",null,"w"),n("mi",null,"S")]),n("mo",null,"="),n("mi",null,"β"),n("mo",null,"+"),n("mi",null,"s"),n("mo",null,","),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"1em"})]),n("msub",null,[n("mi",null,"w"),n("mrow",{"data-mjx-texclass":"ORD"},[n("msup",null,[n("mi",null,"S"),n("mo",null,"†")])])]),n("mo",null,"="),n("mi",null,"β"),n("mo",null,".")])],-1))]),n("p",null,[e[185]||(e[185]=v("They always sum to ",-1)),n("mjx-container",Wh,[(et(),nt("svg",Xh,[...e[175]||(e[175]=[dt("",1)])])),e[176]||(e[176]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mn",null,"4"),n("mi",null,"β"),n("mo",null,"+"),n("mi",null,"c"),n("mo",null,"+"),n("mi",null,"s"),n("mo",null,"="),n("mn",null,"1")])],-1))]),e[186]||(e[186]=v(" (the channel preserves the trace). But ",-1)),e[187]||(e[187]=n("em",null,"single",-1)),e[188]||(e[188]=v(" weights go negative as soon as ",-1)),n("mjx-container",qh,[(et(),nt("svg",jh,[...e[177]||(e[177]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D703",d:"M35 200Q35 302 74 415T180 610T319 704Q320 704 327 704T339 705Q393 701 423 656Q462 596 462 495Q462 380 417 261T302 66T168 -10H161Q125 -10 99 10T60 63T41 130T35 200ZM383 566Q383 668 330 668Q294 668 260 623T204 521T170 421T157 371Q206 370 254 370L351 371Q352 372 359 404T375 484T383 566ZM113 132Q113 26 166 26Q181 26 198 36T239 74T287 161T335 307L340 324H145Q145 321 136 286T120 208T113 132Z",style:{"stroke-width":"3"}})])])],-1)])])),e[178]||(e[178]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"θ")])],-1))]),e[189]||(e[189]=v(" is large enough. The ",-1)),n("mjx-container",Yh,[(et(),nt("svg",Jh,[...e[179]||(e[179]=[dt("",1)])])),e[180]||(e[180]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"R"),n("mi",null,"X")])])],-1))]),e[190]||(e[190]=v(" version is the same mix with ",-1)),n("mjx-container",Kh,[(et(),nt("svg",$h,[...e[181]||(e[181]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D43B",d:"M228 637Q194 637 192 641Q191 643 191 649Q191 673 202 682Q204 683 219 683Q260 681 355 681Q389 681 418 681T463 682T483 682Q499 682 499 672Q499 670 497 658Q492 641 487 638H485Q483 638 480 638T473 638T464 637T455 637Q416 636 405 634T387 623Q384 619 355 500Q348 474 340 442T328 395L324 380Q324 378 469 378H614L615 381Q615 384 646 504Q674 619 674 627T617 637Q594 637 587 639T580 648Q580 650 582 660Q586 677 588 679T604 682Q609 682 646 681T740 680Q802 680 835 681T871 682Q888 682 888 672Q888 645 876 638H874Q872 638 869 638T862 638T853 637T844 637Q805 636 794 634T776 623Q773 618 704 340T634 58Q634 51 638 51Q646 48 692 46H723Q729 38 729 37T726 19Q722 6 716 0H701Q664 2 567 2Q533 2 504 2T458 2T437 1Q420 1 420 10Q420 15 423 24Q428 43 433 45Q437 46 448 46H454Q481 46 514 49Q520 50 522 50T528 55T534 64T540 82T547 110T558 153Q565 181 569 198Q602 330 602 331T457 332H312L279 197Q245 63 245 58Q245 51 253 49T303 46H334Q340 38 340 37T337 19Q333 6 327 0H312Q275 2 178 2Q144 2 115 2T69 2T48 1Q31 1 31 10Q31 12 34 24Q39 43 44 45Q48 46 59 46H65Q92 46 125 49Q139 52 144 61Q147 65 216 339T285 628Q285 635 228 637Z",style:{"stroke-width":"3"}})])])],-1)])])),e[182]||(e[182]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"H")])],-1))]),e[191]||(e[191]=v(" on each side, since ",-1)),n("mjx-container",t7,[(et(),nt("svg",e7,[...e[183]||(e[183]=[dt("",1)])])),e[184]||(e[184]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"R"),n("mi",null,"X")]),n("mo",null,"="),n("mi",null,"H"),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.167em"})]),n("msub",null,[n("mi",null,"R"),n("mi",null,"Z")]),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.167em"})]),n("mi",null,"H")])],-1))]),e[192]||(e[192]=v(".",-1))]),e[492]||(e[492]=n("p",null,[n("strong",null,"RZ(θ) branch weights")],-1)),un(a,{component:Ui(hd)},null,8,["component"]),e[493]||(e[493]=n("p",null,"Legend:",-1)),n("ul",null,[n("li",null,[e[197]||(e[197]=v("bar up = ",-1)),n("mjx-container",n7,[(et(),nt("svg",i7,[...e[193]||(e[193]=[dt("",1)])])),e[194]||(e[194]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"w"),n("mi",null,"k")]),n("mo",null,">"),n("mn",null,"0")])],-1))]),e[198]||(e[198]=v(", bar down = ",-1)),n("mjx-container",s7,[(et(),nt("svg",a7,[...e[195]||(e[195]=[dt("",1)])])),e[196]||(e[196]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"w"),n("mi",null,"k")]),n("mo",null,"<"),n("mn",null,"0")])],-1))])]),n("li",null,[e[205]||(e[205]=v("arrow = the rotated ",-1)),n("mjx-container",r7,[(et(),nt("svg",o7,[...e[199]||(e[199]=[dt("",1)])])),e[200]||(e[200]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mi",null,"ψ")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[206]||(e[206]=v(", ghost = ",-1)),n("mjx-container",l7,[(et(),nt("svg",d7,[...e[201]||(e[201]=[dt("",1)])])),e[202]||(e[202]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",null,"+")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[207]||(e[207]=v(" at ",-1)),n("mjx-container",h7,[(et(),nt("svg",c7,[...e[203]||(e[203]=[dt("",1)])])),e[204]||(e[204]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"θ"),n("mo",null,"="),n("mn",null,"0")])],-1))])]),e[208]||(e[208]=n("li",null,"arc = the sweep",-1))]),n("details",u7,[e[271]||(e[271]=n("summary",null,"Decompose RZ(θ) at θ = π/8 = 22.5 deg",-1)),n("ol",null,[n("li",null,[e[215]||(e[215]=v("Evaluate the trig at ",-1)),n("mjx-container",p7,[(et(),nt("svg",m7,[...e[209]||(e[209]=[dt("",1)])])),e[210]||(e[210]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"θ"),n("mo",null,"="),n("mi",null,"π"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",null,"/")]),n("mn",null,"8")])],-1))]),e[216]||(e[216]=v(": ",-1)),n("mjx-container",f7,[(et(),nt("svg",T7,[...e[211]||(e[211]=[dt("",1)])])),e[212]||(e[212]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"c"),n("mo",null,"="),n("mi",null,"cos"),n("mo",{"data-mjx-texclass":"NONE"},"⁡"),n("mi",null,"θ"),n("mo",null,"≈"),n("mn",null,"0.9239")])],-1))]),e[217]||(e[217]=v(" and ",-1)),n("mjx-container",Q7,[(et(),nt("svg",g7,[...e[213]||(e[213]=[dt("",1)])])),e[214]||(e[214]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"s"),n("mo",null,"="),n("mi",null,"sin"),n("mo",{"data-mjx-texclass":"NONE"},"⁡"),n("mi",null,"θ"),n("mo",null,"≈"),n("mn",null,"0.3827")])],-1))]),e[218]||(e[218]=v(".",-1))]),n("li",null,[e[221]||(e[221]=v("Shared offset: ",-1)),n("mjx-container",x7,[(et(),nt("svg",_7,[...e[219]||(e[219]=[dt("",1)])])),e[220]||(e[220]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"β"),n("mo",null,"="),n("mstyle",{displaystyle:"false",scriptlevel:"0"},[n("mfrac",null,[n("mrow",null,[n("mn",null,"1"),n("mo",null,"−"),n("mi",null,"c"),n("mo",null,"−"),n("mi",null,"s")]),n("mn",null,"4")])]),n("mo",null,"="),n("mstyle",{displaystyle:"false",scriptlevel:"0"},[n("mfrac",null,[n("mrow",null,[n("mn",null,"1"),n("mo",null,"−"),n("mn",null,"0.9239"),n("mo",null,"−"),n("mn",null,"0.3827")]),n("mn",null,"4")])]),n("mo",null,"≈"),n("mo",null,"−"),n("mn",null,"0.0766")])],-1))]),e[222]||(e[222]=v(", already negative.",-1))]),n("li",null,[e[239]||(e[239]=v("Branch weights from ",-1)),n("mjx-container",v7,[(et(),nt("svg",w7,[...e[223]||(e[223]=[dt("",1)])])),e[224]||(e[224]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"w"),n("mi",null,"I")]),n("mo",null,"="),n("mi",null,"β"),n("mo",null,"+"),n("mi",null,"c")])],-1))]),e[240]||(e[240]=v(", ",-1)),n("mjx-container",y7,[(et(),nt("svg",M7,[...e[225]||(e[225]=[dt("",1)])])),e[226]||(e[226]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"w"),n("mi",null,"Z")]),n("mo",null,"="),n("mi",null,"β")])],-1))]),e[241]||(e[241]=v(", ",-1)),n("mjx-container",E7,[(et(),nt("svg",b7,[...e[227]||(e[227]=[dt("",1)])])),e[228]||(e[228]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"w"),n("mi",null,"S")]),n("mo",null,"="),n("mi",null,"β"),n("mo",null,"+"),n("mi",null,"s")])],-1))]),e[242]||(e[242]=v(", ",-1)),n("mjx-container",k7,[(et(),nt("svg",S7,[...e[229]||(e[229]=[dt("",1)])])),e[230]||(e[230]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"w"),n("mrow",{"data-mjx-texclass":"ORD"},[n("msup",null,[n("mi",null,"S"),n("mo",null,"†")])])]),n("mo",null,"="),n("mi",null,"β")])],-1))]),e[243]||(e[243]=v(": ",-1)),n("mjx-container",A7,[(et(),nt("svg",C7,[...e[231]||(e[231]=[dt("",1)])])),e[232]||(e[232]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"w"),n("mi",null,"I")]),n("mo",null,"≈"),n("mo",null,"+"),n("mn",null,"0.847")])],-1))]),e[244]||(e[244]=v(", ",-1)),n("mjx-container",L7,[(et(),nt("svg",R7,[...e[233]||(e[233]=[dt("",1)])])),e[234]||(e[234]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"w"),n("mi",null,"Z")]),n("mo",null,"≈"),n("mo",null,"−"),n("mn",null,"0.077")])],-1))]),e[245]||(e[245]=v(", ",-1)),n("mjx-container",D7,[(et(),nt("svg",H7,[...e[235]||(e[235]=[dt("",1)])])),e[236]||(e[236]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"w"),n("mi",null,"S")]),n("mo",null,"≈"),n("mo",null,"+"),n("mn",null,"0.306")])],-1))]),e[246]||(e[246]=v(", ",-1)),n("mjx-container",F7,[(et(),nt("svg",P7,[...e[237]||(e[237]=[dt("",1)])])),e[238]||(e[238]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"w"),n("mrow",{"data-mjx-texclass":"ORD"},[n("msup",null,[n("mi",null,"S"),n("mo",null,"†")])])]),n("mo",null,"≈"),n("mo",null,"−"),n("mn",null,"0.077")])],-1))]),e[247]||(e[247]=v(".",-1))]),n("li",null,[e[250]||(e[250]=v("Trace check, the signed sum is one: ",-1)),n("mjx-container",I7,[(et(),nt("svg",N7,[...e[248]||(e[248]=[dt("",1)])])),e[249]||(e[249]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mstyle",{displaystyle:"false",scriptlevel:"0"},[n("munder",null,[n("mo",{"data-mjx-texclass":"OP"},"∑"),n("mi",null,"k")]),n("msub",null,[n("mi",null,"w"),n("mi",null,"k")]),n("mo",null,"="),n("mn",null,"0.847"),n("mo",null,"−"),n("mn",null,"0.077"),n("mo",null,"+"),n("mn",null,"0.306"),n("mo",null,"−"),n("mn",null,"0.077"),n("mo",null,"="),n("mn",null,"1.000")])])],-1))]),e[251]||(e[251]=v(".",-1))]),n("li",null,[e[254]||(e[254]=v("Negativity, the absolute values sum to more: ",-1)),n("mjx-container",V7,[(et(),nt("svg",U7,[...e[252]||(e[252]=[dt("",1)])])),e[253]||(e[253]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"γ"),n("mo",null,"="),n("mstyle",{displaystyle:"false",scriptlevel:"0"},[n("munder",null,[n("mo",{"data-mjx-texclass":"OP"},"∑"),n("mi",null,"k")]),n("mo",{"data-mjx-texclass":"ORD",stretchy:"false"},"|"),n("msub",null,[n("mi",null,"w"),n("mi",null,"k")]),n("mo",{"data-mjx-texclass":"ORD",stretchy:"false"},"|"),n("mo",null,"="),n("mn",null,"0.847"),n("mo",null,"+"),n("mn",null,"0.077"),n("mo",null,"+"),n("mn",null,"0.306"),n("mo",null,"+"),n("mn",null,"0.077"),n("mo",null,"≈"),n("mn",null,"1.307")])])],-1))]),e[255]||(e[255]=v(".",-1))])]),n("p",null,[e[264]||(e[264]=n("strong",null,"Result.",-1)),e[265]||(e[265]=v(" Two of the four weights (",-1)),n("mjx-container",B7,[(et(),nt("svg",O7,[...e[256]||(e[256]=[dt("",1)])])),e[257]||(e[257]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"w"),n("mi",null,"Z")])])],-1))]),e[266]||(e[266]=v(" and ",-1)),n("mjx-container",z7,[(et(),nt("svg",G7,[...e[258]||(e[258]=[dt("",1)])])),e[259]||(e[259]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"w"),n("mrow",{"data-mjx-texclass":"ORD"},[n("msup",null,[n("mi",null,"S"),n("mo",null,"†")])])])])],-1))]),e[267]||(e[267]=v(") are negative, so no positive mix gives this rotation. The sampler pays ",-1)),n("mjx-container",Z7,[(et(),nt("svg",W7,[...e[260]||(e[260]=[dt("",1)])])),e[261]||(e[261]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"γ"),n("mo",null,"≈"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mn",{mathvariant:"bold"},"1.31")])])],-1))]),e[268]||(e[268]=v(" per such location and a variance factor of ",-1)),n("mjx-container",X7,[(et(),nt("svg",q7,[...e[262]||(e[262]=[dt("",1)])])),e[263]||(e[263]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msup",null,[n("mi",null,"γ"),n("mn",null,"2")]),n("mo",null,"≈"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mn",{mathvariant:"bold"},"1.71")])])],-1))]),e[269]||(e[269]=v(", already at a modest 22.5 deg tilt.",-1))]),e[272]||(e[272]=n("p",null,[v("The "),n("code",null,"RZ"),v(" channel in "),n("code",null,"qliff.noise.channel"),v(" holds these branches:")],-1)),un(r,{code:"from%20math%20import%20pi%0A%0Afrom%20qliff.noise.channel%20import%20make_channel%0A%0Arz%20%3D%20make_channel(%22RZ%22%2C%20pi%20%2F%208)%0Afor%20weight%2C%20ops%20in%20rz.branches((0%2C))%3A%0A%20%20%20%20label%20%3D%20ops%5B0%5D%5B0%5D%20if%20ops%20else%20%22I%22%0A%20%20%20%20print(f%22%7Blabel%3A%3E5s%7D%20%20%7Bweight%3A%2B.4f%7D%22)%0Aprint(f%22gamma%20%20%7Brz.gamma%3A.4f%7D%22)%0A"},{default:hs(()=>[...e[270]||(e[270]=[n("div",{class:"language-python vp-adaptive-theme line-numbers-mode"},[n("button",{title:"Copy Code",class:"copy"}),n("span",{class:"lang"},"python"),n("pre",{class:"shiki shiki-themes github-light github-dark vp-code",tabindex:"0"},[n("code",null,[n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"from"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," math "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"import"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," pi")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"from"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," qliff.noise.channel "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"import"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," make_channel")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"rz "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," make_channel("),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"RZ"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", pi "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"/"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," 8"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"for"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," weight, ops "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"in"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," rz.branches(("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},",)):")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    label "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," ops["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"]["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"] "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"if"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," ops "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"else"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},' "I"')]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"    print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"f"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"'),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"label"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":>5s"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"  {"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"weight"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":+.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"f"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"gamma  '),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"rz.gamma"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")])])]),n("div",{class:"line-numbers-wrapper","aria-hidden":"true"},[n("span",{class:"line-number"},"1"),n("br"),n("span",{class:"line-number"},"2"),n("br"),n("span",{class:"line-number"},"3"),n("br"),n("span",{class:"line-number"},"4"),n("br"),n("span",{class:"line-number"},"5"),n("br"),n("span",{class:"line-number"},"6"),n("br"),n("span",{class:"line-number"},"7"),n("br"),n("span",{class:"line-number"},"8"),n("br"),n("span",{class:"line-number"},"9"),n("br")])],-1),n("div",{class:"language-output"},[n("span",{class:"lang"},"output"),n("pre",null,[n("code",null,`    I  +0.8472
    Z  -0.0766
    S  +0.3060
S_DAG  -0.0766
gamma  1.3066
`)])],-1)])]),_:1})]),n("div",j7,[e[277]||(e[277]=n("p",{class:"custom-block-title"},"A positive mix cannot do it, a signed mix is exact",-1)),e[278]||(e[278]=n("p",null,"A probability mix of Cliffords only ever gives another Clifford (or stochastic Pauli) channel. It never gives a rotation.",-1)),n("p",null,[e[275]||(e[275]=v("Negative weights break that barrier: the signed sum rebuilds ",-1)),n("mjx-container",Y7,[(et(),nt("svg",J7,[...e[273]||(e[273]=[dt("",1)])])),e[274]||(e[274]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"R"),n("mi",null,"Z")]),n("mo",{stretchy:"false"},"("),n("mi",null,"θ"),n("mo",{stretchy:"false"},")")])],-1))]),e[276]||(e[276]=v(" exactly. The price is the negativity, named next.",-1))])]),e[494]||(e[494]=n("h2",{id:"measure-the-negativity-γ",tabindex:"-1"},[v("Measure the negativity γ "),n("a",{class:"header-anchor",href:"#measure-the-negativity-γ","aria-label":'Permalink to "Measure the negativity γ"'},"​")],-1)),n("p",null,[e[281]||(e[281]=v("The weights sum to ",-1)),n("mjx-container",K7,[(et(),nt("svg",$7,[...e[279]||(e[279]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mn"},[n("path",{"data-c":"31",d:"M213 578L200 573Q186 568 160 563T102 556H83V602H102Q149 604 189 617T245 641T273 663Q275 666 285 666Q294 666 302 660V361L303 61Q310 54 315 52T339 48T401 46H427V0H416Q395 3 257 3Q121 3 100 0H88V46H114Q136 46 152 46T177 47T193 50T201 52T207 57T213 61V578Z",style:{"stroke-width":"3"}})])])],-1)])])),e[280]||(e[280]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mn",null,"1")])],-1))]),e[282]||(e[282]=v(", but their ",-1)),e[283]||(e[283]=n("em",null,"absolute",-1)),e[284]||(e[284]=v(" values sum to more. Define the ",-1)),e[285]||(e[285]=n("strong",null,"negativity",-1)),e[286]||(e[286]=v(":",-1))]),n("mjx-container",tc,[(et(),nt("svg",ec,[...e[287]||(e[287]=[dt("",1)])])),e[288]||(e[288]=n("mjx-assistive-mml",{unselectable:"on",display:"block",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",overflow:"hidden",width:"100%"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML",display:"block"},[n("mi",null,"γ"),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.278em"})]),n("mo",null,"="),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.278em"})]),n("munder",null,[n("mo",{"data-mjx-texclass":"OP"},"∑"),n("mi",null,"k")]),n("mo",{"data-mjx-texclass":"ORD",stretchy:"false"},"|"),n("msub",null,[n("mi",null,"w"),n("mi",null,"k")]),n("mo",{"data-mjx-texclass":"ORD",stretchy:"false"},"|"),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.278em"})]),n("mo",null,"≥"),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.278em"})]),n("mn",null,"1"),n("mo",null,",")])],-1))]),n("p",null,[e[299]||(e[299]=v("with equality exactly when every weight is non-negative (a true probability mix). At ",-1)),n("mjx-container",nc,[(et(),nt("svg",ic,[...e[289]||(e[289]=[dt("",1)])])),e[290]||(e[290]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"θ"),n("mo",null,"="),n("mn",null,"0")])],-1))]),e[300]||(e[300]=v(" the rotation is the identity, all weight sits on ",-1)),n("mjx-container",sc,[(et(),nt("svg",ac,[...e[291]||(e[291]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D43C",d:"M43 1Q26 1 26 10Q26 12 29 24Q34 43 39 45Q42 46 54 46H60Q120 46 136 53Q137 53 138 54Q143 56 149 77T198 273Q210 318 216 344Q286 624 286 626Q284 630 284 631Q274 637 213 637H193Q184 643 189 662Q193 677 195 680T209 683H213Q285 681 359 681Q481 681 487 683H497Q504 676 504 672T501 655T494 639Q491 637 471 637Q440 637 407 634Q393 631 388 623Q381 609 337 432Q326 385 315 341Q245 65 245 59Q245 52 255 50T307 46H339Q345 38 345 37T342 19Q338 6 332 0H316Q279 2 179 2Q143 2 113 2T65 2T43 1Z",style:{"stroke-width":"3"}})])])],-1)])])),e[292]||(e[292]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"I")])],-1))]),e[301]||(e[301]=v(", and ",-1)),n("mjx-container",rc,[(et(),nt("svg",oc,[...e[293]||(e[293]=[dt("",1)])])),e[294]||(e[294]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"γ"),n("mo",null,"="),n("mn",null,"1")])],-1))]),e[302]||(e[302]=v(": the location costs nothing. As ",-1)),n("mjx-container",lc,[(et(),nt("svg",dc,[...e[295]||(e[295]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D703",d:"M35 200Q35 302 74 415T180 610T319 704Q320 704 327 704T339 705Q393 701 423 656Q462 596 462 495Q462 380 417 261T302 66T168 -10H161Q125 -10 99 10T60 63T41 130T35 200ZM383 566Q383 668 330 668Q294 668 260 623T204 521T170 421T157 371Q206 370 254 370L351 371Q352 372 359 404T375 484T383 566ZM113 132Q113 26 166 26Q181 26 198 36T239 74T287 161T335 307L340 324H145Q145 321 136 286T120 208T113 132Z",style:{"stroke-width":"3"}})])])],-1)])])),e[296]||(e[296]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"θ")])],-1))]),e[303]||(e[303]=v(" grows, weights dip negative and ",-1)),n("mjx-container",hc,[(et(),nt("svg",cc,[...e[297]||(e[297]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D6FE",d:"M31 249Q11 249 11 258Q11 275 26 304T66 365T129 418T206 441Q233 441 239 440Q287 429 318 386T371 255Q385 195 385 170Q385 166 386 166L398 193Q418 244 443 300T486 391T508 430Q510 431 524 431H537Q543 425 543 422Q543 418 522 378T463 251T391 71Q385 55 378 6T357 -100Q341 -165 330 -190T303 -216Q286 -216 286 -188Q286 -138 340 32L346 51L347 69Q348 79 348 100Q348 257 291 317Q251 355 196 355Q148 355 108 329T51 260Q49 251 47 251Q45 249 31 249Z",style:{"stroke-width":"3"}})])])],-1)])])),e[298]||(e[298]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"γ")])],-1))]),e[304]||(e[304]=v(" climbs.",-1))]),n("p",null,[e[309]||(e[309]=v("A T gate is ",-1)),n("mjx-container",uc,[(et(),nt("svg",pc,[...e[305]||(e[305]=[dt("",1)])])),e[306]||(e[306]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"R"),n("mi",null,"Z")]),n("mo",{stretchy:"false"},"("),n("mi",null,"π"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",null,"/")]),n("mn",null,"4"),n("mo",{stretchy:"false"},")")])],-1))]),e[310]||(e[310]=v(", so ",-1)),e[311]||(e[311]=n("code",null,"Circuit.T(q)",-1)),e[312]||(e[312]=v(" is this mix at ",-1)),n("mjx-container",mc,[(et(),nt("svg",fc,[...e[307]||(e[307]=[dt("",1)])])),e[308]||(e[308]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"γ"),n("mo",null,"="),n("msqrt",null,[n("mn",null,"2")])])],-1))]),e[313]||(e[313]=v(".",-1))]),e[495]||(e[495]=n("p",null,[n("strong",null,"Negativity γ(θ)")],-1)),un(a,{component:Ui(ud)},null,8,["component"]),n("div",Tc,[e[327]||(e[327]=n("p",{class:"custom-block-title"},"γ is the overhead, not the error",-1)),n("p",null,[e[316]||(e[316]=v("Negativity does not make the answer ",-1)),e[317]||(e[317]=n("em",null,"wrong",-1)),e[318]||(e[318]=v(": the estimate converges to the exact value. It makes it ",-1)),e[319]||(e[319]=n("em",null,"expensive",-1)),e[320]||(e[320]=v(". Each non-Pauli location multiplies the variance of an estimate by about ",-1)),n("mjx-container",Qc,[(et(),nt("svg",gc,[...e[314]||(e[314]=[dt("",1)])])),e[315]||(e[315]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msup",null,[n("mi",null,"γ"),n("mn",null,"2")])])],-1))]),e[321]||(e[321]=v(", so you need more shots for the same error bar.",-1))]),n("p",null,[n("mjx-container",xc,[(et(),nt("svg",_c,[...e[322]||(e[322]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D6FE",d:"M31 249Q11 249 11 258Q11 275 26 304T66 365T129 418T206 441Q233 441 239 440Q287 429 318 386T371 255Q385 195 385 170Q385 166 386 166L398 193Q418 244 443 300T486 391T508 430Q510 431 524 431H537Q543 425 543 422Q543 418 522 378T463 251T391 71Q385 55 378 6T357 -100Q341 -165 330 -190T303 -216Q286 -216 286 -188Q286 -138 340 32L346 51L347 69Q348 79 348 100Q348 257 291 317Q251 355 196 355Q148 355 108 329T51 260Q49 251 47 251Q45 249 31 249Z",style:{"stroke-width":"3"}})])])],-1)])])),e[323]||(e[323]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"γ")])],-1))]),e[324]||(e[324]=v(" measures how far from Clifford the channel is. The ",-1)),e[325]||(e[325]=n("a",{href:"./noise.html"},"noise-sampling",-1)),e[326]||(e[326]=v(" page shows how each shot carries it.",-1))])]),e[496]||(e[496]=n("h2",{id:"damp-a-qubit-to-0⟩",tabindex:"-1"},[v("Damp a qubit to |0⟩ "),n("a",{class:"header-anchor",href:"#damp-a-qubit-to-0⟩","aria-label":'Permalink to "Damp a qubit to |0⟩"'},"​")],-1)),n("p",null,[e[336]||(e[336]=v("Energy loss is unlike a rotation: it cannot be undone, and it has a direction. Amplitude damping with loss probability ",-1)),n("mjx-container",vc,[(et(),nt("svg",wc,[...e[328]||(e[328]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D45D",d:"M23 287Q24 290 25 295T30 317T40 348T55 381T75 411T101 433T134 442Q209 442 230 378L240 387Q302 442 358 442Q423 442 460 395T497 281Q497 173 421 82T249 -10Q227 -10 210 -4Q199 1 187 11T168 28L161 36Q160 35 139 -51T118 -138Q118 -144 126 -145T163 -148H188Q194 -155 194 -157T191 -175Q188 -187 185 -190T172 -194Q170 -194 161 -194T127 -193T65 -192Q-5 -192 -24 -194H-32Q-39 -187 -39 -183Q-37 -156 -26 -148H-6Q28 -147 33 -136Q36 -130 94 103T155 350Q156 355 156 364Q156 405 131 405Q109 405 94 377T71 316T59 280Q57 278 43 278H29Q23 284 23 287ZM178 102Q200 26 252 26Q282 26 310 49T356 107Q374 141 392 215T411 325V331Q411 405 350 405Q339 405 328 402T306 393T286 380T269 365T254 350T243 336T235 326L232 322Q232 321 229 308T218 264T204 212Q178 106 178 102Z",style:{"stroke-width":"3"}})])])],-1)])])),e[329]||(e[329]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"p")])],-1))]),e[337]||(e[337]=v(" splits exactly over three Cliffords. These are the identity, a phase flip ",-1)),n("mjx-container",yc,[(et(),nt("svg",Mc,[...e[330]||(e[330]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D44D",d:"M58 8Q58 23 64 35Q64 36 329 334T596 635L586 637Q575 637 512 637H500H476Q442 637 420 635T365 624T311 598T266 548T228 469Q227 466 226 463T224 458T223 453T222 450L221 448Q218 443 202 443Q185 443 182 453L214 561Q228 606 241 651Q249 679 253 681Q256 683 487 683H718Q723 678 723 675Q723 673 717 649Q189 54 188 52L185 49H274Q369 50 377 51Q452 60 500 100T579 247Q587 272 590 277T603 282H607Q628 282 628 271Q547 5 541 2Q538 0 300 0H124Q58 0 58 8Z",style:{"stroke-width":"3"}})])])],-1)])])),e[331]||(e[331]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"Z")])],-1))]),e[338]||(e[338]=v(", and a ",-1)),e[339]||(e[339]=n("strong",null,"reset",-1)),e[340]||(e[340]=v()),n("mjx-container",Ec,[(et(),nt("svg",bc,[...e[332]||(e[332]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D445",d:"M230 637Q203 637 198 638T193 649Q193 676 204 682Q206 683 378 683Q550 682 564 680Q620 672 658 652T712 606T733 563T739 529Q739 484 710 445T643 385T576 351T538 338L545 333Q612 295 612 223Q612 212 607 162T602 80V71Q602 53 603 43T614 25T640 16Q668 16 686 38T712 85Q717 99 720 102T735 105Q755 105 755 93Q755 75 731 36Q693 -21 641 -21H632Q571 -21 531 4T487 82Q487 109 502 166T517 239Q517 290 474 313Q459 320 449 321T378 323H309L277 193Q244 61 244 59Q244 55 245 54T252 50T269 48T302 46H333Q339 38 339 37T336 19Q332 6 326 0H311Q275 2 180 2Q146 2 117 2T71 2T50 1Q33 1 33 10Q33 12 36 24Q41 43 46 45Q50 46 61 46H67Q94 46 127 49Q141 52 146 61Q149 65 218 339T287 628Q287 635 230 637ZM630 554Q630 586 609 608T523 636Q521 636 500 636T462 637H440Q393 637 386 627Q385 624 352 494T319 361Q319 360 388 360Q466 361 492 367Q556 377 592 426Q608 449 619 486T630 554Z",style:{"stroke-width":"3"}})])])],-1)])])),e[333]||(e[333]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"R")])],-1))]),e[341]||(e[341]=v(" to ",-1)),n("mjx-container",kc,[(et(),nt("svg",Sc,[...e[334]||(e[334]=[dt("",1)])])),e[335]||(e[335]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mn",null,"0")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[342]||(e[342]=v(":",-1))]),n("mjx-container",Ac,[(et(),nt("svg",Cc,[...e[343]||(e[343]=[dt("",1)])])),e[344]||(e[344]=n("mjx-assistive-mml",{unselectable:"on",display:"block",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",overflow:"hidden",width:"100%"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML",display:"block"},[n("msub",null,[n("mi",null,"q"),n("mi",null,"I")]),n("mo",null,"="),n("mstyle",{displaystyle:"false",scriptlevel:"0"},[n("mfrac",null,[n("mrow",null,[n("mo",{stretchy:"false"},"("),n("mn",null,"1"),n("mo",null,"−"),n("mi",null,"p"),n("mo",{stretchy:"false"},")"),n("mo",null,"+"),n("msqrt",null,[n("mn",null,"1"),n("mo",null,"−"),n("mi",null,"p")])]),n("mn",null,"2")])]),n("mo",null,","),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"1em"})]),n("msub",null,[n("mi",null,"q"),n("mi",null,"Z")]),n("mo",null,"="),n("mstyle",{displaystyle:"false",scriptlevel:"0"},[n("mfrac",null,[n("mrow",null,[n("mo",{stretchy:"false"},"("),n("mn",null,"1"),n("mo",null,"−"),n("mi",null,"p"),n("mo",{stretchy:"false"},")"),n("mo",null,"−"),n("msqrt",null,[n("mn",null,"1"),n("mo",null,"−"),n("mi",null,"p")])]),n("mn",null,"2")])]),n("mo",null,","),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"1em"})]),n("msub",null,[n("mi",null,"q"),n("mi",null,"R")]),n("mo",null,"="),n("mi",null,"p"),n("mo",null,".")])],-1))]),n("p",null,[e[355]||(e[355]=v("The middle weight ",-1)),n("mjx-container",Lc,[(et(),nt("svg",Rc,[...e[345]||(e[345]=[dt("",1)])])),e[346]||(e[346]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"q"),n("mi",null,"Z")])])],-1))]),e[356]||(e[356]=v(" is negative for every ",-1)),n("mjx-container",Dc,[(et(),nt("svg",Hc,[...e[347]||(e[347]=[dt("",1)])])),e[348]||(e[348]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mn",null,"0"),n("mo",null,"<"),n("mi",null,"p"),n("mo",null,"<"),n("mn",null,"1")])],-1))]),e[357]||(e[357]=v(", so damping is not a Pauli channel, like the rotation. Its overhead is ",-1)),n("mjx-container",Fc,[(et(),nt("svg",Pc,[...e[349]||(e[349]=[dt("",1)])])),e[350]||(e[350]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"γ"),n("mo",null,"="),n("msqrt",null,[n("mn",null,"1"),n("mo",null,"−"),n("mi",null,"p")]),n("mo",null,"+"),n("mi",null,"p")])],-1))]),e[358]||(e[358]=v(", small at first (",-1)),n("mjx-container",Ic,[(et(),nt("svg",Nc,[...e[351]||(e[351]=[dt("",1)])])),e[352]||(e[352]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"γ"),n("mo",null,"≈"),n("mn",null,"1"),n("mo",null,"+"),n("mstyle",{displaystyle:"false",scriptlevel:"0"},[n("mfrac",null,[n("mi",null,"p"),n("mn",null,"2")])])])],-1))]),e[359]||(e[359]=v(" for small ",-1)),n("mjx-container",Vc,[(et(),nt("svg",Uc,[...e[353]||(e[353]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D45D",d:"M23 287Q24 290 25 295T30 317T40 348T55 381T75 411T101 433T134 442Q209 442 230 378L240 387Q302 442 358 442Q423 442 460 395T497 281Q497 173 421 82T249 -10Q227 -10 210 -4Q199 1 187 11T168 28L161 36Q160 35 139 -51T118 -138Q118 -144 126 -145T163 -148H188Q194 -155 194 -157T191 -175Q188 -187 185 -190T172 -194Q170 -194 161 -194T127 -193T65 -192Q-5 -192 -24 -194H-32Q-39 -187 -39 -183Q-37 -156 -26 -148H-6Q28 -147 33 -136Q36 -130 94 103T155 350Q156 355 156 364Q156 405 131 405Q109 405 94 377T71 316T59 280Q57 278 43 278H29Q23 284 23 287ZM178 102Q200 26 252 26Q282 26 310 49T356 107Q374 141 392 215T411 325V331Q411 405 350 405Q339 405 328 402T306 393T286 380T269 365T254 350T243 336T235 326L232 322Q232 321 229 308T218 264T204 212Q178 106 178 102Z",style:{"stroke-width":"3"}})])])],-1)])])),e[354]||(e[354]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"p")])],-1))]),e[360]||(e[360]=v(").",-1))]),n("p",null,[e[371]||(e[371]=v("It peaks at ",-1)),n("mjx-container",Bc,[(et(),nt("svg",Oc,[...e[361]||(e[361]=[dt("",1)])])),e[362]||(e[362]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"γ"),n("mo",null,"="),n("mn",null,"1.25")])],-1))]),e[372]||(e[372]=v(" at ",-1)),n("mjx-container",zc,[(et(),nt("svg",Gc,[...e[363]||(e[363]=[dt("",1)])])),e[364]||(e[364]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"p"),n("mo",null,"="),n("mstyle",{displaystyle:"false",scriptlevel:"0"},[n("mfrac",null,[n("mn",null,"3"),n("mn",null,"4")])])])],-1))]),e[373]||(e[373]=v(", then falls back to ",-1)),n("mjx-container",Zc,[(et(),nt("svg",Wc,[...e[365]||(e[365]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mn"},[n("path",{"data-c":"31",d:"M213 578L200 573Q186 568 160 563T102 556H83V602H102Q149 604 189 617T245 641T273 663Q275 666 285 666Q294 666 302 660V361L303 61Q310 54 315 52T339 48T401 46H427V0H416Q395 3 257 3Q121 3 100 0H88V46H114Q136 46 152 46T177 47T193 50T201 52T207 57T213 61V578Z",style:{"stroke-width":"3"}})])])],-1)])])),e[366]||(e[366]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mn",null,"1")])],-1))]),e[374]||(e[374]=v(" as ",-1)),n("mjx-container",Xc,[(et(),nt("svg",qc,[...e[367]||(e[367]=[dt("",1)])])),e[368]||(e[368]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"p"),n("mo",{accent:"false",stretchy:"false"},"→"),n("mn",null,"1")])],-1))]),e[375]||(e[375]=v(". A full reset is the Clifford ",-1)),n("mjx-container",jc,[(et(),nt("svg",Yc,[...e[369]||(e[369]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D445",d:"M230 637Q203 637 198 638T193 649Q193 676 204 682Q206 683 378 683Q550 682 564 680Q620 672 658 652T712 606T733 563T739 529Q739 484 710 445T643 385T576 351T538 338L545 333Q612 295 612 223Q612 212 607 162T602 80V71Q602 53 603 43T614 25T640 16Q668 16 686 38T712 85Q717 99 720 102T735 105Q755 105 755 93Q755 75 731 36Q693 -21 641 -21H632Q571 -21 531 4T487 82Q487 109 502 166T517 239Q517 290 474 313Q459 320 449 321T378 323H309L277 193Q244 61 244 59Q244 55 245 54T252 50T269 48T302 46H333Q339 38 339 37T336 19Q332 6 326 0H311Q275 2 180 2Q146 2 117 2T71 2T50 1Q33 1 33 10Q33 12 36 24Q41 43 46 45Q50 46 61 46H67Q94 46 127 49Q141 52 146 61Q149 65 218 339T287 628Q287 635 230 637ZM630 554Q630 586 609 608T523 636Q521 636 500 636T462 637H440Q393 637 386 627Q385 624 352 494T319 361Q319 360 388 360Q466 361 492 367Q556 377 592 426Q608 449 619 486T630 554Z",style:{"stroke-width":"3"}})])])],-1)])])),e[370]||(e[370]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"R")])],-1))]),e[376]||(e[376]=v(" alone, with no negativity.",-1))]),n("p",null,[e[379]||(e[379]=v("On the sphere, damping does not rotate the state. It ",-1)),e[380]||(e[380]=n("em",null,"shrinks",-1)),e[381]||(e[381]=v(" the part on the equator and ",-1)),e[382]||(e[382]=n("em",null,"pulls",-1)),e[383]||(e[383]=v(" the vector toward the north pole ",-1)),n("mjx-container",Jc,[(et(),nt("svg",Kc,[...e[377]||(e[377]=[dt("",1)])])),e[378]||(e[378]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mn",null,"0")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[384]||(e[384]=v(".",-1))]),e[497]||(e[497]=n("p",null,[n("strong",null,"Damping branch weights")],-1)),un(a,{component:Ui(md)},null,8,["component"]),e[498]||(e[498]=n("p",null,"Legend:",-1)),n("ul",null,[n("li",null,[e[387]||(e[387]=v("bar up = positive weight, bar down = the negative ",-1)),n("mjx-container",$c,[(et(),nt("svg",t8,[...e[385]||(e[385]=[dt("",1)])])),e[386]||(e[386]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"q"),n("mi",null,"Z")])])],-1))])]),n("li",null,[e[392]||(e[392]=v("arrow = the damped ",-1)),n("mjx-container",e8,[(et(),nt("svg",n8,[...e[388]||(e[388]=[dt("",1)])])),e[389]||(e[389]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mi",null,"ψ")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[393]||(e[393]=v(", z = the ",-1)),n("mjx-container",i8,[(et(),nt("svg",s8,[...e[390]||(e[390]=[dt("",1)])])),e[391]||(e[391]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",{"data-mjx-texclass":"ORD",fence:"false",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mn",null,"0")]),n("mo",{fence:"false",stretchy:"false"},"⟩")])])],-1))]),e[394]||(e[394]=v(" pole",-1))])]),e[499]||(e[499]=n("h2",{id:"keep-coherence-in-codes",tabindex:"-1"},[v("Keep coherence in codes "),n("a",{class:"header-anchor",href:"#keep-coherence-in-codes","aria-label":'Permalink to "Keep coherence in codes"'},"​")],-1)),e[500]||(e[500]=n("p",null,"Coherent errors compound. Each round adds the same tilt in amplitude, so the tilts can line up across many rounds and many qubits. The logical failure rate then lands well above what the matched depolarizing model predicts.",-1)),n("p",null,[e[397]||(e[397]=v("A simulator that swaps its noise for Pauli noise reports a threshold that is too optimistic. qliff runs the ",-1)),e[398]||(e[398]=n("code",null,"RX",-1)),e[399]||(e[399]=v(", ",-1)),e[400]||(e[400]=n("code",null,"RY",-1)),e[401]||(e[401]=v(", ",-1)),e[402]||(e[402]=n("code",null,"RZ",-1)),e[403]||(e[403]=v(" and ",-1)),e[404]||(e[404]=n("code",null,"AMPLITUDE_DAMP",-1)),e[405]||(e[405]=v(" channel instructions exactly, as the signed mixes on this page, and pays the negativity ",-1)),n("mjx-container",a8,[(et(),nt("svg",r8,[...e[395]||(e[395]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D6FE",d:"M31 249Q11 249 11 258Q11 275 26 304T66 365T129 418T206 441Q233 441 239 440Q287 429 318 386T371 255Q385 195 385 170Q385 166 386 166L398 193Q418 244 443 300T486 391T508 430Q510 431 524 431H537Q543 425 543 422Q543 418 522 378T463 251T391 71Q385 55 378 6T357 -100Q341 -165 330 -190T303 -216Q286 -216 286 -188Q286 -138 340 32L346 51L347 69Q348 79 348 100Q348 257 291 317Q251 355 196 355Q148 355 108 329T51 260Q49 251 47 251Q45 249 31 249Z",style:{"stroke-width":"3"}})])])],-1)])])),e[396]||(e[396]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"γ")])],-1))]),e[406]||(e[406]=v(" in full. Two parts make that work:",-1))]),n("ul",null,[n("li",null,[e[411]||(e[411]=n("a",{href:"/1.0/api/circuit.html#Circuit-sample"},[n("code",null,"Circuit.sample")],-1)),e[412]||(e[412]=v(" draws one branch per location with probability ",-1)),n("mjx-container",o8,[(et(),nt("svg",l8,[...e[407]||(e[407]=[dt("",1)])])),e[408]||(e[408]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mo",{"data-mjx-texclass":"ORD",stretchy:"false"},"|"),n("mi",null,"w"),n("mo",{"data-mjx-texclass":"ORD",stretchy:"false"},"|"),n("mrow",{"data-mjx-texclass":"ORD"},[n("mo",null,"/")]),n("mi",null,"γ")])],-1))]),e[413]||(e[413]=v(". Each shot carries a ",-1)),e[414]||(e[414]=n("strong",null,"signed weight",-1)),e[415]||(e[415]=v(" in ",-1)),e[416]||(e[416]=n("a",{href:"/1.0/api/shots.html#Shots-weights"},[n("code",null,"Shots.weights")],-1)),e[417]||(e[417]=v(": the product of ",-1)),n("mjx-container",d8,[(et(),nt("svg",h8,[...e[409]||(e[409]=[dt("",1)])])),e[410]||(e[410]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mo",null,"±"),n("mi",null,"γ")])],-1))]),e[418]||(e[418]=v(" over its locations. So a Clifford simulator gives the non-Pauli channel on average. ",-1)),e[419]||(e[419]=n("a",{href:"/1.0/api/circuit.html#Circuit-expect"},[n("code",null,"Circuit.expect")],-1)),e[420]||(e[420]=v(" runs that estimator for you.",-1))]),e[421]||(e[421]=dt("",1))]),e[501]||(e[501]=dt("",4)),n("p",null,[e[428]||(e[428]=v("One noise location runs in two phases. First, split ",-1)),n("mjx-container",c8,[(et(),nt("svg",u8,[...e[422]||(e[422]=[dt("",1)])])),e[423]||(e[423]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"R"),n("mi",null,"Z")]),n("mo",{stretchy:"false"},"("),n("mi",null,"θ"),n("mo",{stretchy:"false"},")")])],-1))]),e[429]||(e[429]=v(" once into signed weights over ",-1)),n("mjx-container",p8,[(et(),nt("svg",m8,[...e[424]||(e[424]=[dt("",1)])])),e[425]||(e[425]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mo",{fence:"false",stretchy:"false"},"{"),n("mi",null,"I"),n("mo",null,","),n("mi",null,"Z"),n("mo",null,","),n("mi",null,"S"),n("mo",null,","),n("msup",null,[n("mi",null,"S"),n("mo",null,"†")]),n("mo",{fence:"false",stretchy:"false"},"}")])],-1))]),e[430]||(e[430]=v(". Then sample and reweight in every shot. The signed average is unbiased, and its variance grows with ",-1)),n("mjx-container",f8,[(et(),nt("svg",T8,[...e[426]||(e[426]=[n("g",{stroke:"currentColor",fill:"currentColor","stroke-width":"0",transform:"scale(1,-1)"},[n("g",{"data-mml-node":"math"},[n("g",{"data-mml-node":"mi"},[n("path",{"data-c":"1D6FE",d:"M31 249Q11 249 11 258Q11 275 26 304T66 365T129 418T206 441Q233 441 239 440Q287 429 318 386T371 255Q385 195 385 170Q385 166 386 166L398 193Q418 244 443 300T486 391T508 430Q510 431 524 431H537Q543 425 543 422Q543 418 522 378T463 251T391 71Q385 55 378 6T357 -100Q341 -165 330 -190T303 -216Q286 -216 286 -188Q286 -138 340 32L346 51L347 69Q348 79 348 100Q348 257 291 317Q251 355 196 355Q148 355 108 329T51 260Q49 251 47 251Q45 249 31 249Z",style:{"stroke-width":"3"}})])])],-1)])])),e[427]||(e[427]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mi",null,"γ")])],-1))]),e[431]||(e[431]=v(".",-1))]),e[502]||(e[502]=dt("",2)),n("p",null,[e[436]||(e[436]=v("A one-qubit channel is a real ",-1)),n("mjx-container",Q8,[(et(),nt("svg",g8,[...e[432]||(e[432]=[dt("",1)])])),e[433]||(e[433]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mn",null,"4"),n("mo",null,"×"),n("mn",null,"4")])],-1))]),e[437]||(e[437]=v(" Pauli transfer matrix (PTM), so ",-1)),n("mjx-container",x8,[(et(),nt("svg",_8,[...e[434]||(e[434]=[dt("",1)])])),e[435]||(e[435]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("munder",null,[n("mo",{"data-mjx-texclass":"OP"},"∑"),n("mi",null,"k")]),n("msub",null,[n("mi",null,"w"),n("mi",null,"k")]),n("mstyle",{scriptlevel:"0"},[n("mspace",{width:"0.167em"})]),n("msub",null,[n("mi",null,"C"),n("mi",null,"k")]),n("mo",null,"="),n("msub",null,[n("mi",null,"R"),n("mi",null,"Z")]),n("mo",{stretchy:"false"},"("),n("mi",null,"θ"),n("mo",{stretchy:"false"},")")])],-1))]),e[438]||(e[438]=v(" is a linear system for the weights. The four Clifford PTMs span only three directions.",-1))]),n("p",null,[e[443]||(e[443]=v("The symmetry constraint ",-1)),n("mjx-container",v8,[(et(),nt("svg",w8,[...e[439]||(e[439]=[dt("",1)])])),e[440]||(e[440]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("msub",null,[n("mi",null,"w"),n("mi",null,"Z")]),n("mo",null,"="),n("msub",null,[n("mi",null,"w"),n("mrow",{"data-mjx-texclass":"ORD"},[n("msup",null,[n("mi",null,"S"),n("mo",null,"†")])])])])],-1))]),e[444]||(e[444]=v(" (the closed form's choice) pins the unique answer. A seeded Monte Carlo then shows the signed estimator reaching the exact ",-1)),n("mjx-container",y8,[(et(),nt("svg",M8,[...e[441]||(e[441]=[dt("",1)])])),e[442]||(e[442]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mo",{fence:"false",stretchy:"false"},"⟨"),n("mi",null,"X"),n("mo",{fence:"false",stretchy:"false"},"⟩")])],-1))]),e[445]||(e[445]=v(", at a variance cost.",-1))]),un(r,{code:"import%20numpy%20as%20np%0A%0A%23%20Pauli%20transfer%20matrix%20of%20a%201-qubit%20unitary%20U%3A%20R%5Bi%2C%20j%5D%20%3D%20tr(P_i%20U%20P_j%20U%5Edag)%20%2F%202.%0A%23%20A%20channel%20is%20a%204x4%20real%20matrix%20in%20this%20basis%2C%20so%20%22sum_k%20w_k%20C_k%20%3D%20RZ(theta)%22%0A%23%20becomes%20an%20ordinary%20linear%20system%20for%20the%20weights%20w_k.%0APAULIS%20%3D%20%5B%0A%20%20%20%20np.eye(2%2C%20dtype%3Dcomplex)%2C%0A%20%20%20%20np.array(%5B%5B0.0%2C%201.0%5D%2C%20%5B1.0%2C%200.0%5D%5D%2C%20dtype%3Dcomplex)%2C%0A%20%20%20%20np.array(%5B%5B0.0%2C%20-1.0j%5D%2C%20%5B1.0j%2C%200.0%5D%5D%2C%20dtype%3Dcomplex)%2C%0A%20%20%20%20np.array(%5B%5B1.0%2C%200.0%5D%2C%20%5B0.0%2C%20-1.0%5D%5D%2C%20dtype%3Dcomplex)%2C%0A%5D%0A%0Adef%20ptm(u)%3A%0A%20%20%20%20r%20%3D%20np.zeros((4%2C%204))%0A%20%20%20%20for%20i%20in%20range(4)%3A%0A%20%20%20%20%20%20%20%20for%20j%20in%20range(4)%3A%0A%20%20%20%20%20%20%20%20%20%20%20%20val%20%3D%20np.trace(PAULIS%5Bi%5D%20%40%20u%20%40%20PAULIS%5Bj%5D%20%40%20u.conj().T)%0A%20%20%20%20%20%20%20%20%20%20%20%20r%5Bi%2C%20j%5D%20%3D%20np.real(val)%20%2F%202.0%0A%0A%20%20%20%20return%20r%0A%0Atheta%20%3D%20np.pi%20%2F%208%0Arz%20%3D%20np.diag(%5Bnp.exp(-0.5j%20*%20theta)%2C%20np.exp(0.5j%20*%20theta)%5D)%0A%0A%23%20the%20four%20Cliffords%20diagonal%20in%20Z%3A%20%7BI%2C%20Z%2C%20S%2C%20S_dag%7D%0Abasis%20%3D%20%5B%0A%20%20%20%20(%22I%22%2C%20PAULIS%5B0%5D)%2C%0A%20%20%20%20(%22Z%22%2C%20PAULIS%5B3%5D)%2C%0A%20%20%20%20(%22S%22%2C%20np.diag(%5B1.0%2C%201.0j%5D))%2C%0A%20%20%20%20(%22S_DAG%22%2C%20np.diag(%5B1.0%2C%20-1.0j%5D))%2C%0A%5D%0A%0A%23%2016%20stacked%20PTM%20equations%20in%204%20unknowns.%20The%20four%20PTMs%20are%20linearly%20dependent%0A%23%20(rank%203)%2C%20so%20the%20split%20has%20one%20free%20parameter.%20Append%20the%20symmetric%0A%23%20constraint%20w_Z%20%3D%20w_S_DAG%20that%20the%20closed%20form%20uses%2C%20which%20makes%20it%20unique.%0Aa%20%3D%20np.stack(%5Bptm(u).ravel()%20for%20_name%2C%20u%20in%20basis%5D%2C%20axis%3D1)%0Ab%20%3D%20ptm(rz).ravel()%0Aa%20%3D%20np.vstack(%5Ba%2C%20%5B0.0%2C%201.0%2C%200.0%2C%20-1.0%5D%5D)%0Ab%20%3D%20np.append(b%2C%200.0)%0Aweights%2C%20_res%2C%20_rank%2C%20_sv%20%3D%20np.linalg.lstsq(a%2C%20b%2C%20rcond%3DNone)%0A%0Afor%20(name%2C%20_u)%2C%20w%20in%20zip(basis%2C%20weights)%3A%0A%20%20%20%20print(f%22w_%7Bname%3A%3C5s%7D%20%3D%20%7Bw%3A%2B.4f%7D%22)%0A%0A%23%20the%20solve%20lands%20on%20the%20closed%20form%20beta%20%3D%20(1%20-%20cos%20-%20sin)%20%2F%204%0Ac%2C%20s%20%3D%20np.cos(theta)%2C%20np.sin(theta)%0Abeta%20%3D%20(1.0%20-%20c%20-%20s)%20%2F%204.0%0Aclosed%20%3D%20np.array(%5Bbeta%20%2B%20c%2C%20beta%2C%20beta%20%2B%20s%2C%20beta%5D)%0Aprint(%22matches%20closed%20form%3A%22%2C%20bool(np.allclose(weights%2C%20closed)))%0Aprint(%22rebuilds%20RZ%3A%22%2C%20bool(np.allclose(a%5B%3A16%5D%20%40%20weights%2C%20b%5B%3A16%5D)))%0A%0Agamma%20%3D%20float(np.sum(np.abs(weights)))%0Aprint(f%22sum%20w%20%3D%20%7Bweights.sum()%3A%2B.4f%7D%20%20%20gamma%20%3D%20%7Bgamma%3A.4f%7D%22)%0A%0A%23%20signed%20Monte%20Carlo%3A%20%3CX%3E%20on%20%7C%2B%3E%20after%20RZ(theta).%20The%20exact%20value%20is%20cos(theta).%0A%23%20Draw%20branch%20k%20with%20probability%20%7Cw_k%7C%20%2F%20gamma%2C%20evaluate%20%3CX%3E%20on%20C_k%20%7C%2B%3E%2C%20and%0A%23%20average%20sign(w_k)%20*%20gamma%20*%20outcome.%0Arng%20%3D%20np.random.default_rng(7)%0Aplus%20%3D%20np.array(%5B1.0%2C%201.0%5D%2C%20dtype%3Dcomplex)%20%2F%20np.sqrt(2.0)%0Ax_op%20%3D%20PAULIS%5B1%5D%0A%0Aoutcomes%20%3D%20np.zeros(4)%0Afor%20k%2C%20(_name%2C%20u)%20in%20enumerate(basis)%3A%0A%20%20%20%20psi%20%3D%20u%20%40%20plus%0A%20%20%20%20outcomes%5Bk%5D%20%3D%20np.real(psi.conj()%20%40%20x_op%20%40%20psi)%0A%0Aprobs%20%3D%20np.abs(weights)%20%2F%20gamma%0Asigns%20%3D%20np.sign(weights)%0Ashots%20%3D%20200000%0Adraws%20%3D%20rng.choice(4%2C%20size%3Dshots%2C%20p%3Dprobs)%0Avalues%20%3D%20signs%5Bdraws%5D%20*%20gamma%20*%20outcomes%5Bdraws%5D%0A%0Aprint(f%22exact%20%3CX%3E%20%20%3D%20%7Bnp.cos(theta)%3A.4f%7D%22)%0Aprint(f%22signed%20MC%20%20%3D%20%7Bvalues.mean()%3A.4f%7D%22)%0Aprint(f%22std%2Fshot%20%20%20%3D%20%7Bvalues.std()%3A.4f%7D%20%20(direct%20measurement%3A%20%7Bnp.sin(theta)%3A.4f%7D)%22)%0Aprint(f%22E%5Bv%5E2%5D%20%3D%20%7Bnp.mean(values%20**%202)%3A.4f%7D%20%3C%3D%20gamma%5E2%20%3D%20%7Bgamma%20**%202%3A.4f%7D%22)%0A"},{default:hs(()=>[...e[446]||(e[446]=[n("div",{class:"language-python vp-adaptive-theme line-numbers-mode"},[n("button",{title:"Copy Code",class:"copy"}),n("span",{class:"lang"},"python"),n("pre",{class:"shiki shiki-themes github-light github-dark vp-code",tabindex:"0"},[n("code",null,[n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"import"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," numpy "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"as"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#6A737D","--shiki-dark":"#6A737D"}},"# Pauli transfer matrix of a 1-qubit unitary U: R[i, j] = tr(P_i U P_j U^dag) / 2.")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#6A737D","--shiki-dark":"#6A737D"}},'# A channel is a 4x4 real matrix in this basis, so "sum_k w_k C_k = RZ(theta)"')]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#6A737D","--shiki-dark":"#6A737D"}},"# becomes an ordinary linear system for the weights w_k.")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"PAULIS"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}}," ="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," [")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    np.eye("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"2"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#E36209","--shiki-dark":"#FFAB70"}},"dtype"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"complex"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"),")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    np.array([["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"], ["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"]], "),n("span",{style:{"--shiki-light":"#E36209","--shiki-dark":"#FFAB70"}},"dtype"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"complex"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"),")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    np.array([["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"-"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"j"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"], ["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"j"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"]], "),n("span",{style:{"--shiki-light":"#E36209","--shiki-dark":"#FFAB70"}},"dtype"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"complex"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"),")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    np.array([["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"], ["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"-"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"]], "),n("span",{style:{"--shiki-light":"#E36209","--shiki-dark":"#FFAB70"}},"dtype"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"complex"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"),")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"]")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"def"),n("span",{style:{"--shiki-light":"#6F42C1","--shiki-dark":"#B392F0"}}," ptm"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"(u):")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    r "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.zeros(("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"))")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"    for"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," i "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"in"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," range"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"):")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"        for"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," j "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"in"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," range"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"):")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"            val "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.trace("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"PAULIS"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"[i] "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"@"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," u "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"@"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," PAULIS"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"[j] "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"@"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," u.conj().T)")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"            r[i, j] "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.real(val) "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"/"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," 2.0")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"    return"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," r")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"theta "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.pi "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"/"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," 8")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"rz "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.diag([np.exp("),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"-"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0.5"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"j"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}}," *"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," theta), np.exp("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0.5"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"j"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}}," *"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," theta)])")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#6A737D","--shiki-dark":"#6A737D"}},"# the four Cliffords diagonal in Z: {I, Z, S, S_dag}")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"basis "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," [")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    ("),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"I"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"PAULIS"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"]),")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    ("),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"Z"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"PAULIS"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"3"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"]),")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    ("),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"S"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", np.diag(["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"j"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"])),")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    ("),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"S_DAG"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", np.diag(["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"-"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"j"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"])),")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"]")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#6A737D","--shiki-dark":"#6A737D"}},"# 16 stacked PTM equations in 4 unknowns. The four PTMs are linearly dependent")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#6A737D","--shiki-dark":"#6A737D"}},"# (rank 3), so the split has one free parameter. Append the symmetric")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#6A737D","--shiki-dark":"#6A737D"}},"# constraint w_Z = w_S_DAG that the closed form uses, which makes it unique.")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"a "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.stack([ptm(u).ravel() "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"for"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," _name, u "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"in"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," basis], "),n("span",{style:{"--shiki-light":"#E36209","--shiki-dark":"#FFAB70"}},"axis"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"b "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," ptm(rz).ravel()")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"a "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.vstack([a, ["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"-"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"]])")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"b "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.append(b, "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"weights, _res, _rank, _sv "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.linalg.lstsq(a, b, "),n("span",{style:{"--shiki-light":"#E36209","--shiki-dark":"#FFAB70"}},"rcond"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"None"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"for"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," (name, _u), w "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"in"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," zip"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"(basis, weights):")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"    print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"f"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"w_'),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"name"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":<5s"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}}," = "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"w"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":+.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#6A737D","--shiki-dark":"#6A737D"}},"# the solve lands on the closed form beta = (1 - cos - sin) / 4")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"c, s "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.cos(theta), np.sin(theta)")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"beta "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," ("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}}," -"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," c "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"-"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," s) "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"/"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," 4.0")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"closed "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.array([beta "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"+"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," c, beta, beta "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"+"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," s, beta])")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"matches closed form:"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"bool"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"(np.allclose(weights, closed)))")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"rebuilds RZ:"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"bool"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"(np.allclose(a[:"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"16"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"] "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"@"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," weights, b[:"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"16"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"])))")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"gamma "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," float"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"(np.sum(np.abs(weights)))")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"f"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"sum w = '),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"weights.sum()"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":+.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},"   gamma = "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"gamma"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#6A737D","--shiki-dark":"#6A737D"}},"# signed Monte Carlo: <X> on |+> after RZ(theta). The exact value is cos(theta).")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#6A737D","--shiki-dark":"#6A737D"}},"# Draw branch k with probability |w_k| / gamma, evaluate <X> on C_k |+>, and")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#6A737D","--shiki-dark":"#6A737D"}},"# average sign(w_k) * gamma * outcome.")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"rng "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.random.default_rng("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"7"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"plus "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.array(["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"], "),n("span",{style:{"--shiki-light":"#E36209","--shiki-dark":"#FFAB70"}},"dtype"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"complex"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},") "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"/"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.sqrt("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"2.0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"x_op "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," PAULIS"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"["),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"]")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"outcomes "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.zeros("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"for"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," k, (_name, u) "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"in"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," enumerate"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"(basis):")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    psi "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," u "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"@"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," plus")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    outcomes[k] "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.real(psi.conj() "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"@"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," x_op "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"@"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," psi)")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"probs "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.abs(weights) "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"/"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," gamma")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"signs "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np.sign(weights)")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"shots "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," 200000")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"draws "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," rng.choice("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#E36209","--shiki-dark":"#FFAB70"}},"size"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"shots, "),n("span",{style:{"--shiki-light":"#E36209","--shiki-dark":"#FFAB70"}},"p"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"probs)")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"values "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," signs[draws] "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"*"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," gamma "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"*"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," outcomes[draws]")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"f"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"exact <X>  = '),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"np.cos(theta)"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"f"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"signed MC  = '),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"values.mean()"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"f"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"std/shot   = '),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"values.std()"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},"  (direct measurement: "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"np.sin(theta)"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},')"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"f"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"E[v^2] = '),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"np.mean(values "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"**"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," 2"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}}," <= gamma^2 = "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"gamma "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"**"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," 2"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")])])]),n("div",{class:"line-numbers-wrapper","aria-hidden":"true"},[n("span",{class:"line-number"},"1"),n("br"),n("span",{class:"line-number"},"2"),n("br"),n("span",{class:"line-number"},"3"),n("br"),n("span",{class:"line-number"},"4"),n("br"),n("span",{class:"line-number"},"5"),n("br"),n("span",{class:"line-number"},"6"),n("br"),n("span",{class:"line-number"},"7"),n("br"),n("span",{class:"line-number"},"8"),n("br"),n("span",{class:"line-number"},"9"),n("br"),n("span",{class:"line-number"},"10"),n("br"),n("span",{class:"line-number"},"11"),n("br"),n("span",{class:"line-number"},"12"),n("br"),n("span",{class:"line-number"},"13"),n("br"),n("span",{class:"line-number"},"14"),n("br"),n("span",{class:"line-number"},"15"),n("br"),n("span",{class:"line-number"},"16"),n("br"),n("span",{class:"line-number"},"17"),n("br"),n("span",{class:"line-number"},"18"),n("br"),n("span",{class:"line-number"},"19"),n("br"),n("span",{class:"line-number"},"20"),n("br"),n("span",{class:"line-number"},"21"),n("br"),n("span",{class:"line-number"},"22"),n("br"),n("span",{class:"line-number"},"23"),n("br"),n("span",{class:"line-number"},"24"),n("br"),n("span",{class:"line-number"},"25"),n("br"),n("span",{class:"line-number"},"26"),n("br"),n("span",{class:"line-number"},"27"),n("br"),n("span",{class:"line-number"},"28"),n("br"),n("span",{class:"line-number"},"29"),n("br"),n("span",{class:"line-number"},"30"),n("br"),n("span",{class:"line-number"},"31"),n("br"),n("span",{class:"line-number"},"32"),n("br"),n("span",{class:"line-number"},"33"),n("br"),n("span",{class:"line-number"},"34"),n("br"),n("span",{class:"line-number"},"35"),n("br"),n("span",{class:"line-number"},"36"),n("br"),n("span",{class:"line-number"},"37"),n("br"),n("span",{class:"line-number"},"38"),n("br"),n("span",{class:"line-number"},"39"),n("br"),n("span",{class:"line-number"},"40"),n("br"),n("span",{class:"line-number"},"41"),n("br"),n("span",{class:"line-number"},"42"),n("br"),n("span",{class:"line-number"},"43"),n("br"),n("span",{class:"line-number"},"44"),n("br"),n("span",{class:"line-number"},"45"),n("br"),n("span",{class:"line-number"},"46"),n("br"),n("span",{class:"line-number"},"47"),n("br"),n("span",{class:"line-number"},"48"),n("br"),n("span",{class:"line-number"},"49"),n("br"),n("span",{class:"line-number"},"50"),n("br"),n("span",{class:"line-number"},"51"),n("br"),n("span",{class:"line-number"},"52"),n("br"),n("span",{class:"line-number"},"53"),n("br"),n("span",{class:"line-number"},"54"),n("br"),n("span",{class:"line-number"},"55"),n("br"),n("span",{class:"line-number"},"56"),n("br"),n("span",{class:"line-number"},"57"),n("br"),n("span",{class:"line-number"},"58"),n("br"),n("span",{class:"line-number"},"59"),n("br"),n("span",{class:"line-number"},"60"),n("br"),n("span",{class:"line-number"},"61"),n("br"),n("span",{class:"line-number"},"62"),n("br"),n("span",{class:"line-number"},"63"),n("br"),n("span",{class:"line-number"},"64"),n("br"),n("span",{class:"line-number"},"65"),n("br"),n("span",{class:"line-number"},"66"),n("br"),n("span",{class:"line-number"},"67"),n("br"),n("span",{class:"line-number"},"68"),n("br"),n("span",{class:"line-number"},"69"),n("br"),n("span",{class:"line-number"},"70"),n("br"),n("span",{class:"line-number"},"71"),n("br"),n("span",{class:"line-number"},"72"),n("br"),n("span",{class:"line-number"},"73"),n("br"),n("span",{class:"line-number"},"74"),n("br"),n("span",{class:"line-number"},"75"),n("br"),n("span",{class:"line-number"},"76"),n("br")])],-1),n("div",{class:"language-output"},[n("span",{class:"lang"},"output"),n("pre",null,[n("code",null,`w_I     = +0.8472
w_Z     = -0.0766
w_S     = +0.3060
w_S_DAG = -0.0766
matches closed form: True
rebuilds RZ: True
sum w = +1.0000   gamma = 1.3066
exact <X>  = 0.9239
signed MC  = 0.9228
std/shot   = 0.5951  (direct measurement: 0.3827)
E[v^2] = 1.2057 <= gamma^2 = 1.7071
`)])],-1)])]),_:1}),e[503]||(e[503]=n("h3",{id:"run-it-with-qliff",tabindex:"-1"},[v("Run it with qliff "),n("a",{class:"header-anchor",href:"#run-it-with-qliff","aria-label":'Permalink to "Run it with qliff"'},"​")],-1)),n("p",null,[e[449]||(e[449]=v("The ",-1)),e[450]||(e[450]=n("code",null,"RZ",-1)),e[451]||(e[451]=v(" instruction is the same mix. ",-1)),e[452]||(e[452]=n("code",null,"Circuit.expect",-1)),e[453]||(e[453]=v(" estimates ",-1)),n("mjx-container",E8,[(et(),nt("svg",b8,[...e[447]||(e[447]=[dt("",1)])])),e[448]||(e[448]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mo",{fence:"false",stretchy:"false"},"⟨"),n("mi",null,"X"),n("mo",{fence:"false",stretchy:"false"},"⟩")])],-1))]),e[454]||(e[454]=v(" under it, and the signed shots of ",-1)),e[455]||(e[455]=n("code",null,"Circuit.sample",-1)),e[456]||(e[456]=v(" give the same answer as a weighted mean:",-1))]),un(r,{code:"import%20math%0A%0Aimport%20numpy%20as%20np%0A%0Afrom%20qliff%20import%20Circuit%0A%0Atheta%20%3D%20math.pi%20%2F%208%0Acircuit%20%3D%20Circuit(1).H(0).RZ(0%2C%20theta)%0Avalue%2C%20error%20%3D%20circuit.expect(%22X%22%2C%20shots%3D20_000%2C%20seed%3D1%2C%20error%3DTrue)%0Aprint(f%22%3CX%3E%20%3D%20%7Bvalue%3A.4f%7D%20%2B-%20%7Berror%3A.4f%7D%20%20(exact%20%7Bmath.cos(theta)%3A.4f%7D)%22)%0A%0A%23%20the%20same%20answer%20from%20signed%20shots%3A%20read%20X%20as%20a%20Z%20record%20after%20an%20H%0Ashots%20%3D%20Circuit(1).H(0).RZ(0%2C%20theta).H(0).M(0).sample(20_000%2C%20seed%3D1)%0Aprint(%22weights%3A%22%2C%20np.unique(shots.weights.round(4)))%0Ax%20%3D%201%20-%202%20*%20shots.records%5B%3A%2C%200%5D.astype(int)%0Aprint(f%22mean%20of%20weight%20*%20x%20%3D%20%7Bnp.mean(shots.weights%20*%20x)%3A.4f%7D%22)%0A"},{default:hs(()=>[...e[457]||(e[457]=[n("div",{class:"language-python vp-adaptive-theme line-numbers-mode"},[n("button",{title:"Copy Code",class:"copy"}),n("span",{class:"lang"},"python"),n("pre",{class:"shiki shiki-themes github-light github-dark vp-code",tabindex:"0"},[n("code",null,[n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"import"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," math")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"import"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," numpy "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"as"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," np")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"from"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," qliff "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"import"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," Circuit")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"theta "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," math.pi "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"/"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," 8")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"circuit "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," Circuit("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").H("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").RZ("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", theta)")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"value, error "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," circuit.expect("),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"X"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#E36209","--shiki-dark":"#FFAB70"}},"shots"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"20_000"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#E36209","--shiki-dark":"#FFAB70"}},"seed"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#E36209","--shiki-dark":"#FFAB70"}},"error"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"True"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"f"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"<X> = '),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"value"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}}," +- "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"error"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},"  (exact "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"math.cos(theta)"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},')"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#6A737D","--shiki-dark":"#6A737D"}},"# the same answer from signed shots: read X as a Z record after an H")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"shots "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," Circuit("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").H("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").RZ("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", theta).H("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").M("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").sample("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"20_000"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#E36209","--shiki-dark":"#FFAB70"}},"seed"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"weights:"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", np.unique(shots.weights.round("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")))")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"x "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," 1"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}}," -"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," 2"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}}," *"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," shots.records[:, "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"].astype("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"int"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"f"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"mean of weight * x = '),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"np.mean(shots.weights "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"*"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," x)"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")])])]),n("div",{class:"line-numbers-wrapper","aria-hidden":"true"},[n("span",{class:"line-number"},"1"),n("br"),n("span",{class:"line-number"},"2"),n("br"),n("span",{class:"line-number"},"3"),n("br"),n("span",{class:"line-number"},"4"),n("br"),n("span",{class:"line-number"},"5"),n("br"),n("span",{class:"line-number"},"6"),n("br"),n("span",{class:"line-number"},"7"),n("br"),n("span",{class:"line-number"},"8"),n("br"),n("span",{class:"line-number"},"9"),n("br"),n("span",{class:"line-number"},"10"),n("br"),n("span",{class:"line-number"},"11"),n("br"),n("span",{class:"line-number"},"12"),n("br"),n("span",{class:"line-number"},"13"),n("br"),n("span",{class:"line-number"},"14"),n("br"),n("span",{class:"line-number"},"15"),n("br"),n("span",{class:"line-number"},"16"),n("br")])],-1),n("div",{class:"language-output"},[n("span",{class:"lang"},"output"),n("pre",null,[n("code",null,`<X> = 0.9237 +- 0.0010  (exact 0.9239)
weights: [-1.3066  1.3066]
mean of weight * x = 0.9267
`)])],-1)])]),_:1}),n("p",null,[e[460]||(e[460]=v("Every shot weighs ",-1)),n("mjx-container",k8,[(et(),nt("svg",S8,[...e[458]||(e[458]=[dt("",1)])])),e[459]||(e[459]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mo",null,"±"),n("mi",null,"γ"),n("mo",null,"="),n("mo",null,"±"),n("mn",null,"1.3066")])],-1))]),e[461]||(e[461]=v(", and only the sign changes from shot to shot.",-1))]),e[504]||(e[504]=n("p",null,[v("The "),n("code",null,"coherent"),v(" decoder reads a circuit with these channels directly. Here it decodes a 3-qubit repetition memory with a coherent turn on each code qubit, in both bases. "),n("code",null,"Circuit.dem()"),v(" refuses the same circuit:")],-1)),un(r,{code:"from%20qliff%20import%20Both%2C%20Circuit%0Afrom%20qliff.decoders%20import%20coherent%0Afrom%20qliff.errors%20import%20Unsupported%0A%0A%0Adef%20memory(basis%3A%20str%2C%20theta%3A%20float)%20-%3E%20Circuit%3A%0A%20%20%20%20%23%20a%203-qubit%20repetition%20memory%2C%20one%20round%2C%20a%20coherent%20turn%20on%20each%20code%20qubit%0A%20%20%20%20%23%20about%20the%20axis%20that%20flips%20it%20(Z%3A%20RX%20on%20the%20bit-flip%20code%2C%20X%3A%20RZ%20on%20its%20dual)%0A%20%20%20%20c%20%3D%20Circuit(5)%0A%20%20%20%20if%20basis%20%3D%3D%20%22X%22%3A%0A%20%20%20%20%20%20%20%20c.H(0%2C%201%2C%202)%0A%20%20%20%20for%20q%20in%20range(3)%3A%0A%20%20%20%20%20%20%20%20c.RX(q%2C%20theta)%20if%20basis%20%3D%3D%20%22Z%22%20else%20c.RZ(q%2C%20theta)%0A%20%20%20%20if%20basis%20%3D%3D%20%22Z%22%3A%0A%20%20%20%20%20%20%20%20c.CX(0%2C%203).CX(1%2C%203).CX(1%2C%204).CX(2%2C%204).M(3%2C%204)%0A%20%20%20%20else%3A%0A%20%20%20%20%20%20%20%20c.H(3%2C%204).CX(3%2C%200).CX(3%2C%201).CX(4%2C%201).CX(4%2C%202).H(3%2C%204).M(3%2C%204).H(0%2C%201%2C%202)%0A%20%20%20%20c.M(0%2C%201%2C%202)%0A%20%20%20%20c.detector(0).detector(1).detector(0%2C%202%2C%203).detector(1%2C%203%2C%204)%0A%20%20%20%20c.observable(0%2C%202)%0A%0A%20%20%20%20return%20c%0A%0A%0Aexperiment%20%3D%20Both(%7Bbasis%3A%20memory(basis%2C%200.45)%20for%20basis%20in%20%22XZ%22%7D)%0Atry%3A%0A%20%20%20%20experiment%5B%22Z%22%5D.dem()%0Aexcept%20Unsupported%3A%0A%20%20%20%20print(%22no%20detector%20error%20model%20holds%20this%20noise%22)%0A%0Ashots%20%3D%20experiment.sample(20_000%2C%20seed%3D1)%0Aresult%20%3D%20coherent(shots)%0Afor%20basis%20in%20%22XZ%22%3A%0A%20%20%20%20flipped%20%3D%20shots%5Bbasis%5D.weights%5Bshots%5Bbasis%5D.observables%5B%3A%2C%200%5D%20%3D%3D%201%5D.sum()%20%2F%2020_000%0A%20%20%20%20print(f%22%7Bbasis%7D%3A%20coherent%20fails%20%7Bresult%5Bbasis%5D.rate%3A.4f%7D%2C%20never%20correcting%20fails%20%7Bflipped%3A.4f%7D%22)%0A"},{default:hs(()=>[...e[462]||(e[462]=[n("div",{class:"language-python vp-adaptive-theme line-numbers-mode"},[n("button",{title:"Copy Code",class:"copy"}),n("span",{class:"lang"},"python"),n("pre",{class:"shiki shiki-themes github-light github-dark vp-code",tabindex:"0"},[n("code",null,[n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"from"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," qliff "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"import"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," Both, Circuit")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"from"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," qliff.decoders "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"import"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," coherent")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"from"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," qliff.errors "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"import"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," Unsupported")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"def"),n("span",{style:{"--shiki-light":"#6F42C1","--shiki-dark":"#B392F0"}}," memory"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"(basis: "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"str"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", theta: "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"float"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},") -> Circuit:")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#6A737D","--shiki-dark":"#6A737D"}},"    # a 3-qubit repetition memory, one round, a coherent turn on each code qubit")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#6A737D","--shiki-dark":"#6A737D"}},"    # about the axis that flips it (Z: RX on the bit-flip code, X: RZ on its dual)")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    c "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," Circuit("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"5"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"    if"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," basis "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"=="),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},' "X"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},":")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"        c.H("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"2"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"    for"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," q "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"in"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," range"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"3"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"):")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"        c.RX(q, theta) "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"if"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," basis "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"=="),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},' "Z"'),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}}," else"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," c.RZ(q, theta)")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"    if"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," basis "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"=="),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},' "Z"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},":")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"        c.CX("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"3"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").CX("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"3"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").CX("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").CX("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"2"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").M("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"3"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"    else"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},":")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"        c.H("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"3"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").CX("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"3"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").CX("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"3"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").CX("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").CX("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"2"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").H("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"3"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").M("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"3"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").H("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"2"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    c.M("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"2"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    c.detector("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").detector("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").detector("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"2"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"3"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},").detector("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"3"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"4"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    c.observable("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"2"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"    return"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," c")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"experiment "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," Both({basis: memory(basis, "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0.45"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},") "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"for"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," basis "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"in"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},' "XZ"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"})")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"try"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},":")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    experiment["),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"Z"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"].dem()")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"except"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," Unsupported:")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"    print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"no detector error model holds this noise"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"}),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"shots "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," experiment.sample("),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"20_000"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},", "),n("span",{style:{"--shiki-light":"#E36209","--shiki-dark":"#FFAB70"}},"seed"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"result "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," coherent(shots)")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"for"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," basis "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"in"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},' "XZ"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},":")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"    flipped "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"="),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}}," shots[basis].weights[shots[basis].observables[:, "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"0"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"] "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"=="),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," 1"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"].sum() "),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"/"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}}," 20_000")]),v(`
`),n("span",{class:"line"},[n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"    print"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"("),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},"f"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"'),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"basis"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},": coherent fails "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"result[basis].rate"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},", never correcting fails "),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"{"),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},"flipped"),n("span",{style:{"--shiki-light":"#D73A49","--shiki-dark":"#F97583"}},":.4f"),n("span",{style:{"--shiki-light":"#005CC5","--shiki-dark":"#79B8FF"}},"}"),n("span",{style:{"--shiki-light":"#032F62","--shiki-dark":"#9ECBFF"}},'"'),n("span",{style:{"--shiki-light":"#24292E","--shiki-dark":"#E1E4E8"}},")")])])]),n("div",{class:"line-numbers-wrapper","aria-hidden":"true"},[n("span",{class:"line-number"},"1"),n("br"),n("span",{class:"line-number"},"2"),n("br"),n("span",{class:"line-number"},"3"),n("br"),n("span",{class:"line-number"},"4"),n("br"),n("span",{class:"line-number"},"5"),n("br"),n("span",{class:"line-number"},"6"),n("br"),n("span",{class:"line-number"},"7"),n("br"),n("span",{class:"line-number"},"8"),n("br"),n("span",{class:"line-number"},"9"),n("br"),n("span",{class:"line-number"},"10"),n("br"),n("span",{class:"line-number"},"11"),n("br"),n("span",{class:"line-number"},"12"),n("br"),n("span",{class:"line-number"},"13"),n("br"),n("span",{class:"line-number"},"14"),n("br"),n("span",{class:"line-number"},"15"),n("br"),n("span",{class:"line-number"},"16"),n("br"),n("span",{class:"line-number"},"17"),n("br"),n("span",{class:"line-number"},"18"),n("br"),n("span",{class:"line-number"},"19"),n("br"),n("span",{class:"line-number"},"20"),n("br"),n("span",{class:"line-number"},"21"),n("br"),n("span",{class:"line-number"},"22"),n("br"),n("span",{class:"line-number"},"23"),n("br"),n("span",{class:"line-number"},"24"),n("br"),n("span",{class:"line-number"},"25"),n("br"),n("span",{class:"line-number"},"26"),n("br"),n("span",{class:"line-number"},"27"),n("br"),n("span",{class:"line-number"},"28"),n("br"),n("span",{class:"line-number"},"29"),n("br"),n("span",{class:"line-number"},"30"),n("br"),n("span",{class:"line-number"},"31"),n("br"),n("span",{class:"line-number"},"32"),n("br"),n("span",{class:"line-number"},"33"),n("br"),n("span",{class:"line-number"},"34"),n("br"),n("span",{class:"line-number"},"35"),n("br")])],-1),n("div",{class:"language-output"},[n("span",{class:"lang"},"output"),n("pre",null,[n("code",null,`no detector error model holds this noise
X: coherent fails 0.0032, never correcting fails 0.0520
Z: coherent fails 0.0062, never correcting fails 0.0441
`)])],-1)])]),_:1}),n("div",A8,[e[480]||(e[480]=n("p",{class:"custom-block-title"},"What to remember",-1)),n("p",null,[e[465]||(e[465]=v("Coherent rotations and amplitude damping cannot be a ",-1)),e[466]||(e[466]=n("em",null,"positive",-1)),e[467]||(e[467]=v(" mix of Cliffords, but they ",-1)),e[468]||(e[468]=n("em",null,"can",-1)),e[469]||(e[469]=v(" be a ",-1)),e[470]||(e[470]=n("strong",null,"signed",-1)),e[471]||(e[471]=v(" one. The weights still sum to 1, and ",-1)),n("mjx-container",C8,[(et(),nt("svg",L8,[...e[463]||(e[463]=[dt("",1)])])),e[464]||(e[464]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mo",{"data-mjx-texclass":"OP"},"∑"),n("mo",{"data-mjx-texclass":"ORD",stretchy:"false"},"|"),n("mi",null,"w"),n("mo",{"data-mjx-texclass":"ORD",stretchy:"false"},"|"),n("mo",null,"="),n("mi",null,"γ"),n("mo",null,"≥"),n("mn",null,"1")])],-1))]),e[472]||(e[472]=v(" measures how far from Clifford the channel is.",-1))]),n("p",null,[e[477]||(e[477]=v("Coherent errors add up in amplitude (",-1)),n("mjx-container",R8,[(et(),nt("svg",D8,[...e[473]||(e[473]=[dt("",1)])])),e[474]||(e[474]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mo",null,"∝"),n("mi",null,"θ")])],-1))]),e[478]||(e[478]=v("), faster than a Pauli flip of the same size (",-1)),n("mjx-container",H8,[(et(),nt("svg",F8,[...e[475]||(e[475]=[dt("",1)])])),e[476]||(e[476]=n("mjx-assistive-mml",{unselectable:"on",display:"inline",style:{top:"0px",left:"0px",clip:"rect(1px, 1px, 1px, 1px)","-webkit-touch-callout":"none","-webkit-user-select":"none","-khtml-user-select":"none","-moz-user-select":"none","-ms-user-select":"none","user-select":"none",position:"absolute",padding:"1px 0px 0px 0px",border:"0px",display:"block",width:"auto",overflow:"hidden"}},[n("math",{xmlns:"http://www.w3.org/1998/Math/MathML"},[n("mo",null,"∝"),n("msup",null,[n("mi",null,"θ"),n("mn",null,"2")])])],-1))]),e[479]||(e[479]=v("). So a QEC simulator must model them exactly, not flatten them into coin flips.",-1))])])])}}});export{B8 as __pageData,O8 as default};
