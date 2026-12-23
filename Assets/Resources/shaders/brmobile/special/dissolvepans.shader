Shader "BRMobile/ArtVFX/DissolvePans" {
	Properties {
		[Enum(SrcAlpha,5,One,1,OneMinusSrcAlpha,10)] _SourceAlpha ("Source", Float) = 5
		[Enum(SrcAlpha,5,One,1,OneMinusSrcAlpha,10)] _DestAlpha ("Dest", Float) = 10
		[Header(CustomXY_UVSpeed___Z_Dissolve___W_MaskR)] [Toggle] _MaskRorA ("Mask From R or A", Float) = 0
		_MainTex ("Particle Or Mask Texture", 2D) = "white" {}
		[Toggle] _HardEdge ("HardEdge", Float) = 0
		_DissolveTex ("Dissolve(R)", 2D) = "" {}
		_DissovleColor ("HardEdge RGB:Color A:InvWidth", Vector) = (1,1,1,0.01)
		_Insten ("Insten(R)", Vector) = (4,0,0,0)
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