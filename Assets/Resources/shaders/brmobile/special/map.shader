Shader "BRMobile/Special/Map 1" {
	Properties {
		[Header(Background)] _MainTex ("Base (RGB), Alpha (A)", 2D) = "white" {}
		_OuterColor ("Outer Zone Color", Vector) = (1,1,1,1)
		[Toggle] _CELLGAME ("Cell Game", Float) = 0
		[Header(Circle Safezone Properties)] _OuterInnerCenterPos ("Outer & Inner Circle Center", Vector) = (0.5,0.5,0.5,0.5)
		_NextCircleCenterPos ("Next Center", Vector) = (0.5,0.5,0,0)
		_DottedCircleCenterPos ("Dotted Circle Center", Vector) = (0.5,0.5,0,0)
		_Repeat ("Repeat", Range(0.0001, 1)) = 0.12
		_CircleRadius ("Radii", Vector) = (0.1,0.1,0.1,0)
		_CircleLineWidth ("Line Widths", Vector) = (0.002,0.002,0.002,0)
		[Header(Rectangle Safezone Properties)] _OuterCenterForward ("Outer Center Forward", Vector) = (0.5,0.5,0,1)
		_OuterSize ("Outer Size", Vector) = (0,0,0,0)
	}
	//DummyShaderTextExporter
	SubShader{
		Tags { "RenderType"="Opaque" }
		LOD 200

		Pass
		{
			HLSLPROGRAM
			#pragma vertex vert
			#pragma fragment frag

			float4x4 unity_ObjectToWorld;
			float4x4 unity_MatrixVP;
			float4 _MainTex_ST;

			struct Vertex_Stage_Input
			{
				float4 pos : POSITION;
				float2 uv : TEXCOORD0;
			};

			struct Vertex_Stage_Output
			{
				float2 uv : TEXCOORD0;
				float4 pos : SV_POSITION;
			};

			Vertex_Stage_Output vert(Vertex_Stage_Input input)
			{
				Vertex_Stage_Output output;
				output.uv = (input.uv.xy * _MainTex_ST.xy) + _MainTex_ST.zw;
				output.pos = mul(unity_MatrixVP, mul(unity_ObjectToWorld, input.pos));
				return output;
			}

			Texture2D<float4> _MainTex;
			SamplerState sampler_MainTex;

			struct Fragment_Stage_Input
			{
				float2 uv : TEXCOORD0;
			};

			float4 frag(Fragment_Stage_Input input) : SV_TARGET
			{
				return _MainTex.Sample(sampler_MainTex, input.uv.xy);
			}

			ENDHLSL
		}
	}
}